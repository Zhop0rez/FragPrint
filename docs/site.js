const content = {
 en: {
 h1:'CS2 highlights',h2:'on autopilot.',lead:'Drop in a demo, pick a player and let FragPrint turn the best rounds into a first-person video.',download:'Download for Windows',watch:'Watch the full reel',chapters:'Inside the reel',jump:'Pick a scene to jump to it',how:'How it works',
 clips:['Automatic selection','600 FPS → 60 FPS','Custom weapon skins','Motion blur'],
 steps:[['Open your demo','Choose a local CS2 replay and select the player whose view you want to record.'],['Pick the moments','Use Best moments, filter for headshots or multi-kills, and adjust the start and end of any clip.'],['Export your video','Save one highlight reel or separate clips. Turn on Final video only to skip the extra files.']],
 faq:[['What do I need to install?','Windows x64, Steam, CS2 and about 4 GB of free space for setup. The installer downloads its components. Leave extra room for recordings.'],['Can I record while I play?','Close CS2 first. FragPrint opens a separate replay session with -insecure. Never join online matches in that session. Exit it fully before playing.'],['Do I need a second display?','No. Record on your current monitor or use the optional virtual display. Windows asks for confirmation before installing its driver.'],['Are my demos uploaded?','FragPrint analyzes and records your demos locally. The installer needs internet access to download its tools.']]
 },
 ru: {
 h1:'Хайлайты CS2',h2:'на автомате.',lead:'Загрузи демку и выбери игрока. FragPrint найдёт лучшие моменты и соберёт ролик от первого лица.',download:'Скачать для Windows',watch:'Смотреть ролик',chapters:'Что умеет FragPrint',jump:'Нажми на кадр, чтобы перейти к эпизоду',how:'Как это работает',
 clips:['Автоотбор моментов','600 FPS → 60 FPS','Свои скины оружия','Размытие в движении'],
 steps:[['Открой демку','Выбери запись матча CS2 и укажи, от чьего лица записать хайлайты.'],['Отбери моменты','Попробуй «Лучшие моменты» или отфильтруй хедшоты и мультикиллы. Границы каждого клипа можно подвинуть.'],['Сохрани нарезку','Экспортируй один ролик или отдельные клипы. Чтобы сэкономить место, включи сохранение только итогового видео.']],
 faq:[['Что нужно для установки?','Windows x64, Steam, CS2 и около 4 ГБ свободного места для установки. Установщик скачает компоненты через интернет. Для записи понадобится дополнительное место.'],['Могу ли я играть во время записи?','Сначала закрой CS2. FragPrint открывает демку в отдельном сеансе с -insecure. Не заходи в онлайн-матчи из этого сеанса. Полностью закрой его перед игрой.'],['Нужен ли второй монитор?','Нет. Пиши на основном экране или включи виртуальный дисплей. Перед установкой драйвера Windows запросит подтверждение.'],['Куда загружаются мои демки?','Разбор демо и запись проходят на твоём компьютере. Интернет нужен установщику для загрузки инструментов.']]
 },
 uk: {
 h1:'Хайлайти CS2',h2:'автоматично.',lead:'Відкрий демку й вибери гравця. FragPrint знайде найкращі моменти та збере відео від першої особи.',download:'Завантажити для Windows',watch:'Дивитися відео',chapters:'Можливості FragPrint',jump:'Натисни на кадр, щоб перейти до епізоду',how:'Як це працює',
 clips:['Автоматичний відбір','600 FPS → 60 FPS','Власні скіни зброї','Розмиття в русі'],
 steps:[['Відкрий демку','Вибери запис матчу CS2 та гравця, від чийого імені записати відео.'],['Вибери моменти','Спробуй «Найкращі моменти» або відбери хедшоти й мультикіли. Межі кожного кліпу можна змінити.'],['Збережи відео','Експортуй один ролик або окремі кліпи. Щоб заощадити місце, увімкни збереження лише підсумкового відео.']],
 faq:[['Що потрібно для встановлення?','Windows x64, Steam, CS2 та приблизно 4 ГБ вільного місця. Інсталятор завантажить компоненти з інтернету. Для запису потрібне додаткове місце.'],['Чи можна грати під час запису?','Спочатку закрий CS2. FragPrint відкриває демку в окремому сеансі з -insecure. Не заходь в онлайн-матчі з цього сеансу. Повністю закрий його перед грою.'],['Чи потрібен другий монітор?','Ні. Записуй на основному екрані або ввімкни віртуальний дисплей. Windows попросить підтвердити встановлення драйвера.'],['Куди завантажуються мої демки?','Аналіз та запис відбуваються на твоєму комп’ютері. Інтернет потрібен інсталятору для завантаження інструментів.']]
 }
};
const $=s=>document.querySelector(s);
const film=$('#film'), cover=$('.poster'), select=$('select');
const scenes=[['pick',13.52],['fps',19.65],['skins',29.49],['blur',46.7]];
function playAt(t){
 cover.hidden=true;
 if (t!==undefined) film.currentTime=t;
 film.play().catch(err=>{if(err.name!=='AbortError') film.controls=true});
}
cover.onclick=()=>playAt(0);
film.onended=()=>{cover.hidden=false};
film.ontimeupdate=()=>document.querySelectorAll('.clip').forEach((el,i)=>{
 const start=scenes[i][1];
 el.classList.toggle('active',film.currentTime>=start&&film.currentTime<start+3.1)
});
function language(k){
 const l=content[k];
 document.documentElement.lang=k;select.value=k;
 document.querySelectorAll('[data-t]').forEach(n=>n.textContent=l[n.dataset.t]);
 cover.setAttribute('aria-label',l.watch);
 $('#items').innerHTML=scenes.map(([img,t],i)=>'<button class="clip"><span class="shot"><img alt="" src="'+img+'.jpg"><span class="time"><svg><use href="#play"/></svg>00:'+Math.floor(t)+'</span></span>'+l.clips[i]+'</button>').join('');
 document.querySelectorAll('.clip').forEach((el,i)=>el.onclick=()=>{
  playAt(scenes[i][1]);film.focus({preventScroll:true});film.scrollIntoView({block:'center'});
 });
 $('ol').innerHTML=l.steps.map(([h,p])=>'<li>'+h+'<p>'+p+'</p></li>').join('');
 $('#answers').innerHTML=l.faq.map(([h,p])=>'<details><summary>'+h+'</summary><p>'+p+'</p></details>').join('');
}
let locale=navigator.language.slice(0,2);
try{locale=localStorage.getItem('ff-language')||locale}catch{}
language(Object.hasOwn(content,locale)?locale:'en');
select.onchange=()=>{language(select.value);try{localStorage.setItem('ff-language',select.value)}catch{}};
if(location.hash==='#showcase') $('#showcase').scrollIntoView({block:'center'});
const timer=document.querySelector('.under span:last-child');
film.addEventListener('timeupdate',()=>{
 const t=Math.floor(film.currentTime);
 timer.textContent=String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')+' / 01:14';
});
film.addEventListener('play',()=>{cover.hidden=true});
