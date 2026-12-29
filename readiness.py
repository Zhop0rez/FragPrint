"""First-run checks and disk estimates for capture and export."""
import shutil
from pathlib import Path

import storage
from i18n import local


def check_space(rows, options):
    from engine import ranges
    from render import cachebase
    spans = ranges(rows)
    width, height = options['size']
    rate = width * height * options['fps'] / (1920 * 1080 * 60)
    duration = sum(s['b'] - s['a'] for s in spans) / 64
    missing = []
    for span in spans:
        kill = span['kills'][0]
        path = cachebase(options) / kill['key'] / kill['id'] / f"{span['a']}_{span['b']}.mp4"
        if not path.is_file():
            missing.append((span['b'] - span['a']) / 64)
    # Allow for variable bitrate, the longest untrimmed take and concurrent output.
    work = (sum(missing) + max(missing, default=0)) * 14 * rate
    if options.get('blur'):
        work += duration * max(50, options.get('mbps', 0)) / 8
    output_rate = options.get('mbps') or 110 * rate
    if options['codec'] == 'DNxHR':
        output_rate = 520 * rate
    seconds = sum(k['b'] - k['a'] for k in rows) / 64
    if options['mode'] == 'all':
        duration = duration * 4 + seconds
    elif options['mode'] == 'kill':
        duration = seconds
    volumes = {}
    for folder, mb in [(storage.ROOT, work), (storage.output(), duration * output_rate / 8)]:
        volume = folder.stat().st_dev
        volumes[volume] = folder, volumes.get(volume, (None, 0))[1] + mb
    for folder, mb in volumes.values():
        free = shutil.disk_usage(folder).free / 2**30
        estimate = .25 + 1.2 * mb / 1024
        if free < estimate:
            raise OSError(local('Мало места', 'Low disk space', 'Мало місця') +
                          f' {folder.drive}  {free:.2f} / ~{estimate:.2f} GB')


def inspect_system():
    from exporter import prepare_export, hw_ok
    from virtual_display import monitors
    from native_display import device_path
    import ctypes as ct
    from native_display import DisplayDevice
    adapter = DisplayDevice()
    adapter.size = ct.sizeof(adapter)
    cards = []
    index = 0
    while ct.windll.user32.EnumDisplayDevicesW(None, index, ct.byref(adapter), 0):
        index += 1
        if adapter.flags & 1 and adapter.label not in cards:
            cards.append(adapter.label)
    hardware = hw_ok()
    codecs = []
    for codec in ('H.264', 'H.265', 'AV1', 'DNxHR'):
        try:
            prepare_export(dict(codec=codec, gpu=hardware, size=[1280,720], fps=60))
            codecs.append(codec)
        except RuntimeError:
            pass
    return dict(cards=cards, gpu=hardware, codecs=codecs, screens=monitors(), virtual=bool(device_path()))


def welcome(window):
    from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPushButton,
                                   QFileDialog, QCheckBox, QMessageBox)
    from PySide6.QtCore import QThread, Signal
    class Probe(QThread):
        ready = Signal(object)
        def run(self):
            try:
                self.ready.emit(inspect_system())
            except Exception as error:
                self.ready.emit(error)

    dialog = QDialog(window)
    dialog.setWindowTitle('FragPrint')
    dialog.setMinimumWidth(530)
    dialog.resize(560,380)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(26,24,26,24)
    layout.setSpacing(14)
    layout.addWidget(QLabel('<h2>' + local('Первая настройка','First setup','Перше налаштування') + '</h2>'))
    result = QLabel(local('Проверяем видеокарту и кодеки…','Checking GPU and codecs…','Перевіряємо відеокарту й кодеки…'))
    result.setWordWrap(True)
    layout.addWidget(result)
    game = storage.game()
    game_button = QPushButton()
    def refresh():
        found = game and (game / 'bin/win64/cs2.exe').is_file()
        game_button.setText('Counter-Strike 2   ✓' if found else local('Выбрать cs2.exe','Locate cs2.exe','Вибрати cs2.exe'))
        game_button.setToolTip(str(game or ''))
    def choose():
        nonlocal game
        file, _ = QFileDialog.getOpenFileName(dialog,'Counter-Strike 2',str(storage.ROOT),'CS2 (cs2.exe)')
        if file and Path(file).as_posix().lower().endswith('/bin/win64/cs2.exe'):
            game = Path(file).parents[2]
            storage.save(game=str(game))
            refresh()
    refresh()
    game_button.clicked.connect(choose)
    layout.addWidget(game_button)
    output = QPushButton(str(storage.output()))
    def choose_output():
        directory = QFileDialog.getExistingDirectory(dialog,'FragPrint',str(storage.output()))
        if directory:
            try:
                storage.select_output(directory)
                output.setText(directory)
            except (ValueError,OSError) as exc:
                QMessageBox.warning(dialog,'FragPrint',str(exc))
    output.clicked.connect(choose_output)
    layout.addWidget(QLabel(local('Папка экспорта','Export folder','Папка експорту')))
    output.setToolTip(str(storage.output()))
    layout.addWidget(output)
    virtual = QCheckBox(local('Временный экран Parsec VDD','Temporary Parsec VDD display','Тимчасовий екран Parsec VDD'))
    virtual.setChecked(window.virtual.isChecked())
    virtual.hide()
    layout.addWidget(virtual)
    layout.addWidget(QLabel(local('Запись демо запустит CS2 с -insecure.', 'Demo capture starts CS2 with -insecure.', 'Запис демо запустить CS2 з -insecure.')))
    finish = QPushButton(local('Готово','Finish','Готово'))
    finish.setObjectName('accent')
    finish.setEnabled(False)
    finish.clicked.connect(dialog.accept)
    layout.addWidget(finish)
    probe = Probe(dialog)
    def show(data):
        if isinstance(data, Exception):
            result.setText(str(data))
        else:
            result.setText(' · '.join(data['cards']) + '\n' + '   /   '.join(data['codecs']) +
                           '\n' + ('NVENC' if data['gpu'] else 'CPU'))
            virtual.setVisible(data['virtual'])
            if not (storage.ROOT / 'session.json').exists():
                window.gpu.setChecked(data['gpu'])
                window.mode.setCurrentIndex(6)
                if len(data['screens']) == 1 and data['virtual']:
                    virtual.setChecked(True)
                if any(w >= 1920 and h >= 1080 for x,y,w,h,primary in data['screens'].values()):
                    window.size.setCurrentIndex(1)
        finish.setEnabled(True)
    probe.ready.connect(show)
    probe.start()
    accepted = dialog.exec()
    probe.wait()
    if accepted:
        window.virtual.setChecked(virtual.isChecked())
        storage.save(configured=True)
