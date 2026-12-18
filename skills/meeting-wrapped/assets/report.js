/* Meeting Wrapped renderer 1.7.0. Data is text, never HTML. No network requests. */
(()=>{'use strict';
const d=JSON.parse(document.getElementById('report-data').textContent),root=document.getElementById('report-content'),nav=document.querySelector('.chapter-nav');
const E=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined&&text!==null)e.textContent=String(text);return e};
const append=(host,...children)=>{children.filter(Boolean).forEach(c=>host.append(c));return host};
const P=(text,cls)=>E('p',cls,text),A=value=>Array.isArray(value)?value:[],sources=new Map(A(d.sources).map(x=>[x.id,x])),chapters=[];
const tones={green:['#35552e','#bfcdb4'],purple:['#694b7b','#d5c6df'],blue:['#3e6683','#c1d2de'],amber:['#805727','#ddcfb6']};
function chapter(id,label,deck,tone='green'){const s=E('section');s.id=id;s.setAttribute('aria-labelledby',id+'-title');const h=E('h2','',label);h.id=id+'-title';const head=append(E('div','section-head'),h,deck?P(deck,'deck'):null);head.prepend(E('span','chapter-index',String(chapters.length+1).padStart(2,'0')));
s.append(head);s.style.setProperty('--chapter-ink',tones[tone][0]);s.style.setProperty('--chapter-rule',tones[tone][1]);root.append(s);chapters.push(s);const link=E('a','',label);link.href='#'+id;nav.append(link);return s}
const noteStore=new WeakMap();
function info(host,item={}){const ids=[...new Set(A(item.sourceIds))].filter(id=>sources.has(id));if(!item.note&&!ids.length)return;const btn=E('button','info');btn.type='button';btn.setAttribute('aria-label','查看来源与说明');btn.setAttribute('aria-expanded','false');const glyph=E('span','','i');glyph.setAttribute('aria-hidden','true');btn.append(glyph);noteStore.set(btn,{note:item.note,ids});const cluster=E('span','info-cluster'),last=host.lastChild;if(last?.nodeType===3){const chars=Array.from(last.textContent),tail=chars.splice(-2).join('');last.textContent=chars.join('');cluster.append(document.createTextNode(tail))}cluster.append(btn);host.append(cluster)}
function paragraph(host,text,cls,item){const p=P(text,cls);if(item)info(p,item);host.append(p);return p}
const plain=text=>String(text||'').replaceAll('样本平均发言占比','这几次对话里，你说了多少').replaceAll('样本','这些记录').replaceAll('统计口径','怎么算的').replaceAll('子集','这组记录');
function metric(host,m){const a=E('article','stat'),label=E('span','meta',plain(m.label));a.append(label);const value=E('strong','value',m.value);if(m.unit)value.append(E('span','unit',m.unit));a.append(value);if(m.caption)paragraph(a,plain(m.caption),'',m);else info(label,m);host.append(a)}
function bindTabs(tablist,buttons,panels,onSelect){const select=index=>{buttons.forEach((b,i)=>{b.setAttribute('aria-selected',String(i===index));b.tabIndex=i===index?0:-1;panels[i].hidden=i!==index});onSelect?.(index)};buttons.forEach((b,i)=>{b.addEventListener('click',()=>select(i));b.addEventListener('keydown',ev=>{let n;if(ev.key==='ArrowRight')n=(i+1)%buttons.length;else if(ev.key==='ArrowLeft')n=(i+buttons.length-1)%buttons.length;else if(ev.key==='Home')n=0;else if(ev.key==='End')n=buttons.length-1;if(n!==undefined){ev.preventDefault();select(n);buttons[n].focus()}})});select(0);return select}
function tabButton(label,id,panel){const b=E('button','',label);b.id=id;b.type='button';b.setAttribute('role','tab');b.setAttribute('aria-controls',panel.id);panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby',id);return b}
if(d.meta.demo){const banner=P('虚构演示数据 · 仅用于检验版式，不代表任何真实用户','demo-banner');document.body.prepend(banner)}
document.title=d.meta.title||'Meeting Wrapped';document.getElementById('report-date').textContent='截至 '+d.meta.cutoff;
// Capture the unrendered report once. Do not serialize UI state or open dialogs.
const original='<!doctype html>\n'+document.documentElement.outerHTML;
const printButton=document.querySelector('.print');
function fileOptions(host,blob,name,status){
 function add(label,run){
  const b=E('button','',label);b.type='button';
  b.onclick=async()=>{
   try{await run()}catch(e){status.textContent=e.name==='AbortError'?'已取消。':'当前窗口限制了这项操作，请试试旁边的保存方式。'}
  };
  host.append(b);
 }
 if(window.showSaveFilePicker)add('另存为',async()=>{
  const handle=await window.showSaveFilePicker({suggestedName:name});
  const stream=await handle.createWritable();
  await stream.write(blob);await stream.close();status.textContent='已保存 '+name;
 });
 try{
  const file=new File([blob],name,{type:blob.type});
  if(navigator.share&&navigator.canShare?.({files:[file]}))
   add('系统分享',()=>navigator.share({files:[file]}));
 }catch{}
}
printButton.onclick=()=>{
 const old=document.querySelector('.report-save');
 if(old){old.querySelector('button').click();return}
 const panel=E('aside','report-save'),close=E('button','','关闭'),actions=E('div','save-actions');
 const status=P('保存的网页含个人记录。若没有弹出打印窗口，请在系统浏览器中打开原文件。');
 status.setAttribute('role','status');
 panel.append(close,E('strong','','保存完整回顾'),actions,status);
 printButton.closest('.masthead').after(panel);
 const printNow=E('button','','打印报告');
 printNow.onclick=()=>{
  status.textContent='如果没有出现打印窗口，请用系统浏览器打开原文件，再从菜单选择打印。';
  try{window.print()}catch{}
 };
 const blob=new Blob([original],{type:'text/html'}),link=E('a','','下载网页');
 link.download='Moonix-回顾.html';
 let url;
 try{link.href=url=URL.createObjectURL(blob)}catch{link.href='data:text/html;charset=utf-8,'+encodeURIComponent(original)}
 link.onclick=()=>status.textContent='若下载没有开始，可试试另存为，或在原附件菜单中保存网页。';
 actions.append(link,printNow);fileOptions(actions,blob,link.download,status);
 close.onclick=()=>{panel.remove();if(url)setTimeout(()=>URL.revokeObjectURL(url),60000);printButton.focus()};
 close.focus();
};

const notes=d.reflections||{};
function respond(node,text){if(text)node.append(P(text,'kind-word'))}
const hero=E('header','hero');
const greeting=E('div','greeting');
for(const line of (notes.hello||'嗨，见字如面。\n岁末了，想陪你回听几段声音。').split(/\n+/)){
 if(line.trim())greeting.append(P(line.trim()));
}
hero.append(greeting);
append(hero,E('h1','',d.overview.headline));paragraph(hero,d.overview.description,'hero-description');const heroSurface=E('div','hero-surface'),heroNumber=E('div','hero-number');append(heroNumber,E('div','metric-label',d.overview.durationLabel));if(d.overview.hours!==undefined){const hn=E('strong','value',d.overview.hours);hn.append(E('span','unit','小时'));heroNumber.append(hn);if(d.overview.days!==undefined)heroNumber.append(P('凝固了约 '+d.overview.days+' 天的岁月。'))}else heroNumber.append(P('时长暂未提供，先从记录里的主题开始回看。'));paragraph(heroNumber,d.overview.caption,'meta hero-caption',d.overview);const wave=E('div','wave');wave.setAttribute('aria-hidden','true');[16,32,54,78,112,142,176,134,96,56,92,145,195,156,110,78,112,170,135,95,60,38].forEach(n=>{const x=E('span');x.style.setProperty('--h',n+'px');wave.append(x)});append(heroSurface,heroNumber,wave);append(hero,heroSurface,P(d.meta.range+' · '+d.meta.timezone,'scope'));root.append(hero);
const pc=chapter('personality','我的会议人格','','purple'),persona=E('div','persona'),lead=E('div');lead.append(E('h3','',d.persona.name));
const intro=d.persona.tagline||d.persona.summary;
if(intro)paragraph(lead,intro,'persona-line',{note:[d.persona.tagline&&d.persona.summary,d.persona.note].filter(Boolean).join('\n'),sourceIds:d.persona.sourceIds});
respond(lead,notes.personality);
persona.append(lead);
const palettes={EI:['#f5e8d4','#8b5928','内省与交流'],SN:['#eee3f4','#745489','联想与系统'],TF:['#e3eee5','#3f6b56','依据与逻辑'],JP:['#e2edf4','#3e6683','探索与章法']};
function percent(axis){
 return axis.score.fillPercent+'%';
}
function scoreNote(axis){
 const s=axis.score;
 return Object.entries(s.shares).map(([letter,n])=>letter+' '+n+'%').join(' / ')+
  ' · '+s.records+' 条记录，'+Object.keys(s.scenes).length+' 种场景'+(s.basis==='combined'?'（含推断）':'');
}
function axisGlyph(axis,ink){
 const svg=(tag,attrs)=>{
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  return el;
 };
 const height=axis.score.fillPercent;
 // Self-contained shapes share the same top and baseline, even in embedded viewers.
 const paths={
  E:'M17 12H48V20H26V28H46V36H26V44H48V52H17Z',
  I:'M27 12H37V52H27Z',
  S:'M48 24H39C38 17 26 17 26 23C26 29 49 26 49 40C49 56 16 56 15 39H24C25 47 39 46 39 41C39 35 16 38 16 24C16 8 47 8 48 24Z',
  N:'M15 52V12H24L40 37V12H49V52H40L24 27V52Z',
  T:'M14 12H50V20H37V52H27V20H14Z',
  F:'M18 12H48V20H27V29H45V37H27V52H18Z',
  J:'M37 12H47V38C47 57 16 57 16 38V35H25V38C25 46 37 46 37 38Z',
  P:'M17 12H35C55 12 55 39 35 39H26V52H17ZM26 20V31H34C42 31 42 20 34 20Z'
 };
 const glyph=svg('svg',{class:'axis-letter',viewBox:'0 0 64 64','data-fill':height+'%'});
 const title=svg('title',{});title.textContent=axis.letter;
 const shape={d:paths[axis.letter],fill:ink,'fill-rule':'evenodd'};
 const top=52-40*height/100;
 const liquid=svg('svg',{y:top,width:64,height:64-top,overflow:'hidden'});
 liquid.append(svg('path',{...shape,transform:'translate(0 '+(-top)+')'}));
 glyph.append(title,svg('path',{...shape,'fill-opacity':.09,stroke:ink,'stroke-width':1}),liquid);
 return glyph;
}
{const side=E('div'),tabs=E('div','axis-tabs'),panels=[],buttons=[];tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','查看四维依据');d.persona.axes.forEach((axis,i)=>{const panel=E('article','axis-panel');panel.id='axis-'+axis.key;append(panel,E('h4','',axis.title));paragraph(panel,axis.description,'axis-description',axis);const button=tabButton('', 'axis-tab-'+axis.key,panel);button.className='axis-tab';const colors=palettes[axis.key];button.style.setProperty('--letter-ink',colors[1]);const glyph=axisGlyph(axis,colors[1]);glyph.setAttribute('aria-hidden','true');append(button,glyph,E('span','axis-percent',percent(axis)),E('small','',colors[2]));button.setAttribute('aria-label',axis.key+'：'+axis.letter+'，判断把握'+percent(axis)+'，查看依据');tabs.append(button);buttons.push(button);panels.push(panel)});const legend=E('div','confidence','判断把握');
info(legend,{note:'填色表示判断把握。记录少、说法有分歧或换个场景结论就变，填色会更浅。下方是按场景平衡后的两端占比，不是测评概率。\n'+d.persona.axes.map(scoreNote).join('\n')});
side.append(legend,tabs,...panels);persona.append(side);const select=bindTabs(tabs,buttons,panels,index=>{const c=palettes[d.persona.axes[index].key];pc.style.setProperty('--chapter-bg',c[0]);pc.style.setProperty('--chapter-ink',c[1]);persona.style.setProperty('--axis-ink',c[1])});const n=d.persona.axes.findIndex(x=>x.key==='SN');if(n>=0)select(n)}pc.append(persona);
const facets=A(d.persona.facets);
if(facets.length){
 const groups=['work','life','other'].map(k=>facets.filter(f=>(f.context||'work')===k));
 const ordered=[];
 while(groups.some(g=>g.length))for(const g of groups)if(g.length)ordered.push(g.shift());
 const box=E('details','persona-facets'),rows=E('div','angle-list');
 box.append(E('summary','','换个场景看你 · '+ordered.length+' 个瞬间'),rows);
 rows.setAttribute('aria-live','polite');
 const pages=Math.ceil(ordered.length/2),counter=E('span','meta');
 let page=0;
 function showAngles(){
  rows.replaceChildren();
  for(const f of ordered.slice(page*2,page*2+2)){
   const row=E('div');
   row.append(E('strong','',f.label));
   paragraph(row,f.text,'persona-summary',{sourceIds:f.sourceIds});
   rows.append(row);
  }
  counter.textContent=(page+1)+' / '+pages;
 }
 if(pages>1){
  const nav=E('div','angle-controls');
  for(const delta of [-1,1]){
   const b=E('button',delta<0?'angle-prev':'angle-next',delta<0?'上一组':'下一组');
   b.type='button';b.onclick=()=>{page=(page+delta+pages)%pages;showAngles()};
   nav.append(b);
   if(delta<0)nav.append(counter);
  }
  box.append(nav);
 }
 showAngles();pc.append(box);
}

const rhythm=chapter('rhythm','我的节奏','','blue'),stats=E('div'),grid=E('div','stats');
function pair(title,value,unit,detail,items=[],note=''){
 const card=E('article','stat'),label=E('span','meta',title);
 info(label,{sourceIds:items.flatMap(x=>A(x.sourceIds)),note:[note,...items.flatMap(x=>[x.caption,x.note])].filter(Boolean).join('\n')});
 const number=E('strong','value',value);
 if(unit)number.append(E('span','unit',unit));
 append(card,label,number,P(detail,'paired-detail'));grid.append(card)
}
const findMetric=pattern=>d.metrics.find(m=>pattern.test(m.label));
const duration=findMetric(/^(累计音频时长|录音时长|音频时长)$/),audio=findMetric(/录音条数|音频条数|录音数/),
 tasks=findMetric(/^(我的待办|待办|待办数|行动项)$/),done=findMetric(/^(标记完成|已完成|完成数)$/),topics=d.topicSummary;
const hours=d.overview.hours??duration?.value;
if(hours!=null||audio)pair('录音',hours??audio.value,hours!=null?'小时':'条',hours!=null&&audio?'共 '+audio.value+' 条录音':'',[duration,audio].filter(Boolean));
if(tasks)pair('待办',tasks.value,'项',done?'已标记完成 '+done.value+' 项':'',[tasks,done].filter(Boolean));
if(topics){
 const t=topics;
 pair('聊过的话题',t.count,'种',t.rate?'平均每小时聊 '+t.rate+' 个':'来自 '+t.records+' 条录音',[],
 '在 '+t.records+' 条可分类的录音中，'+t.breakdown+'。'+(t.rate?'\n按其中 '+t.timed+' 条有时长的录音计算。同一话题每条只算一次，共 '+t.occurrences+' 次。数值越低，话题通常越集中。':''))
}
for(const m of d.metrics)if(![duration,audio,tasks,tasks&&done].includes(m))metric(grid,m);
stats.id='stats';stats.append(grid);rhythm.append(stats);
respond(rhythm,notes.rhythm||(Number(hours)>=24?'这么多声音，光是从头听一遍都要一整天。辛苦啦，今天挑喜欢的听就好。':'有些话说完就飘走了。还好，你留住了它们。'));
function bars(host,items){const max=Math.max(0,...items.map(x=>x.value));items.forEach(m=>{const row=E('div','bar-row'),track=E('div','bar-track'),fill=E('div','bar-fill');fill.style.width=(max?m.value/max*100:0)+'%';track.append(fill);track.setAttribute('aria-hidden','true');const data=E('div','bar-data',m.value+(m.unit?' '+m.unit:''));if(m.caption)data.append(E('small','',m.caption));append(row,E('span','',m.label),track,data);host.append(row)})}
function heatmap(panel,r){
 const dates=A(r.dailyStarts),months=new Map();
 for(const x of dates){
  const key=x.date.slice(0,7);
  if(!months.has(key))months.set(key,new Map());
  months.get(key).set(+x.date.slice(-2),x.count);
 }
 const keys=[...months.keys()].sort();
 const monthIndex=k=>Number(k.slice(0,4))*12+Number(k.slice(-2));
 const monthNumbers=r.months.map(m=>parseInt(m.label,10));
 const span=keys.length?monthIndex(keys[keys.length-1])-monthIndex(keys[0])+1:Math.max(...monthNumbers)-Math.min(...monthNumbers)+1;
 if(r.monthBasis!=='startCount'||span<3)return false;
 const grid=E('div','heat-grid'),legend=E('div','heat-key'),readout=E('span');
 const max=Math.max(...(dates.length?dates.map(x=>x.count):r.months.map(x=>x.value)));
 const shade=n=>n?Math.ceil(n/max*4):0;
 readout.setAttribute('aria-live','polite');
 readout.textContent=dates.length?'点亮的日子里，哪天最忙？':'按月统计开场次数';
 const scale=E('span','heat-scale','少');
 for(let i=1;i<=4;i++)scale.append(E('i','heat-'+i));
 scale.append('多');legend.append(readout,scale);panel.append(legend,grid);
 if(!keys.length){
  grid.classList.add('heat-months');
  for(const m of r.months)grid.append(append(E('div','heat-'+shade(m.value)),E('span','',m.label),E('strong','',m.value+' 次')));
  return true;
 }
 const day=86400000,counts=new Map(dates.map(x=>[x.date,x.count]));
 const ordered=[...counts.keys()].sort();
 const first=Date.parse(ordered[0]),last=Date.parse(ordered[ordered.length-1]);
 const monday=first-((new Date(first).getUTCDay()+6)%7)*day;
 const weeks=Math.floor((last-monday)/(7*day))+1;
 const strip=E('div','heat-strip'),labels=E('div','heat-labels');
 grid.classList.add('heat-window');
 grid.style.setProperty('--weeks',weeks);
 grid.append(strip,labels);
 const peak=ordered.find(k=>counts.get(k)===max);
 const describe=iso=>iso.slice(5,7)+' 月 '+iso.slice(8)+' 日 · '+(counts.get(iso)||0)+' 次开场';
 readout.textContent='高峰日 '+describe(peak);
 let selected,previous=-5;
 for(let stamp=monday;stamp<=last;stamp+=day){
  const iso=new Date(stamp).toISOString().slice(0,10);
  if(stamp<first){strip.append(E('span'));continue}
  const n=counts.get(iso)||0,cell=E('button','heat-'+shade(n));
  cell.type='button';cell.dataset.date=iso;
  cell.setAttribute('aria-label',iso.slice(0,4)+' 年 '+describe(iso));
  const select=()=>{
   selected?.classList.remove('chosen');selected=cell;
   cell.classList.add('chosen');readout.textContent=describe(iso);
  };
  cell.onfocus=cell.onclick=cell.onmouseenter=select;
  if(iso===peak){selected=cell;cell.classList.add('chosen')}
  strip.append(cell);
  const col=Math.floor((stamp-monday)/(7*day));
  if((stamp===first||iso.endsWith('-01'))&&col-previous>=3){
   const label=E('span','',Number(iso.slice(5,7))+'月');
   label.style.gridColumnStart=col+1;labels.append(label);previous=col;
  }
 }
 return true;
}
if(d.rhythm&&(['months','week','dayparts'].some(k=>A(d.rhythm[k]).length)||d.rhythm.longestRecording)){const r=d.rhythm,section=rhythm,tabs=E('div','tabs rhythm-tabs'),view=E('div','rhythm-view');tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','选择时间粒度');const keys=[['months','按月','monthBasis'],['week','按星期','weekBasis'],['dayparts','按时段','daypartBasis']],available=keys.filter(([k])=>A(r[k]).length);const panels=[],buttons=[];
const timeMinutes=t=>Number(t.slice(0,2))*60+Number(t.slice(3)),rangeText=b=>String(Math.floor(b.startMinute/60)).padStart(2,'0')+':00—'+String(Math.floor(b.endMinute/60)).padStart(2,'0')+':00';
for(const [key,label,basis] of available){const panel=E('div','rhythm-plot');panel.id='rhythm-'+key;const count=r.timeSampleCount,unit=r.population==='meetings'?'场会议':'条录音';paragraph(panel,'按录音开始次数 · '+count+' '+unit,'chart-meta',{note:'时区：'+d.meta.timezone+'。按开始月份、开始日期的星期或开始时段归类，跨界记录整条归开始组。星期一至日不等于法定工作日。'+(r.note||'')});
if(key==='dayparts'){const max=Math.max(0,...r.dayparts.map(x=>x.value));r.dayparts.forEach((item,i)=>{const bucket=r.daypartRanges[i],row=E('div','daypart-row'),head=E('div','daypart-head'),label=E('span','daypart-label',item.label);const marks=E('div','time-marks');if(r.startExtremes)for(const [kind,word] of [['earliest','最早'],['latest','最晚']]){const t=r.startExtremes[kind],m=timeMinutes(t);if(m>=bucket.startMinute&&m<bucket.endMinute){
 const tag=E('button','time-mark',word);tag.type='button';tag.setAttribute('aria-expanded','false');
 noteStore.set(tag,{note:word+'开场 · '+t,ids:A(r.startExtremes.sourceIds)});marks.append(tag)
}}info(marks,{note:rangeText(bucket)+'，开始时刻落在此范围内计入本组；含开始时刻，不含结束时刻。'});append(head,label,marks);const track=E('div','bar-track'),fill=E('div','bar-fill');fill.style.width=(max?item.value/max*100:0)+'%';track.append(fill);append(row,head,append(E('div','daypart-data'),track,E('span','bar-data',item.value+' '+(item.unit||'条'))));panel.append(row)})}else if(key!=="months"||!heatmap(panel,r))bars(panel,r[key]);const button=tabButton(label,'rhythm-tab-'+key,panel);tabs.append(button);buttons.push(button);panels.push(panel)}
const day=panels.find(el=>el.id==='rhythm-dayparts');
if(day&&(r.startExtremes||A(r.hourlyStarts).length)){
 const typePanel=E('div','rhythm-type');typePanel.id='rhythm-type';
 const title=E('h3','rhythm-type-title',scheduleTitle(r));typePanel.append(title);
 if(A(r.hourlyStarts).length&&r.timeSampleCount){
  const peak=Math.max(...r.hourlyStarts),hour=r.hourlyStarts.indexOf(peak);
  if(peak>0&&r.hourlyStarts.lastIndexOf(peak)!==hour){
   const hours=r.hourlyStarts.flatMap((n,h)=>n===peak?[h]:[]);
   typePanel.append(P((hours.length<=4?hours.map(h=>h+' 点').join('、')+'这几个时段':hours.length+' 个小时段')+'并列第一，各有 '+peak+' 次开场。','rhythm-type-description'));
  }else if(peak>0)typePanel.append(P(hour+' 点到 '+(hour+1)+' 点开场最多，共 '+peak+' 次。','rhythm-type-description'))
 }
 day.insertBefore(typePanel,day.firstChild)
}
section.append(tabs);
if(r.longestRecording){const x=r.longestRecording,details=E('details','longest-recording'),summary=E('summary','','你还记得你录制最长的一次是哪一次吗？'),hours=Math.floor(x.seconds/3600),minutes=Math.floor(x.seconds%3600/60),length=hours?hours+' 小时'+(minutes?' '+minutes+' 分':''):minutes?minutes+' 分':Math.round(x.seconds)+' 秒';details.append(summary);const answer=E('div','longest-answer');paragraph(answer,length+' · '+x.title,'longest-value',x);const caution=x.seconds>14400?'录音超过四小时，可能有一段忘了结束。':'';
const reaction=[x.reflection,caution].filter(Boolean).join(' ');
if(reaction)paragraph(answer,reaction,'longest-reaction');
answer.append(E('time','meta',x.date));details.append(answer);section.append(details)}view.append(...panels);section.append(view);if(buttons.length)bindTabs(tabs,buttons,panels);}

function scheduleTitle(r){
 const counts=A(r.hourlyStarts),peak=Math.max(...counts);
 if(counts.length!==24||!(peak>0))return '开场时间';
 const peaks=counts.flatMap((n,h)=>n===peak?[h]:[]);
 const band=h=>h<6||h>=22?'深夜':h<9?'清晨':h<12?'上午':h<18?'午后':'晚间';
 const period=band(peaks[0]);
 if(peaks.some(h=>band(h)!==period))return '多个开场高峰';
 const night=counts.reduce((n,c,h)=>n+(band(h)==='深夜'?c:0),0);
 if(period==='深夜'&&night>=3&&night*2>=counts.reduce((a,b)=>a+b,0))return '夜猫子型';
 return period+'开场型';
}

const themes=chapter('themes','我的主旋律','','purple'),tg=E('div','progress-list');
for(const t of A(d.progress)){
 const a=E('article','progress-topic'),intro=E('div','progress-intro');
 if(t.meetingCount!==undefined)intro.append(E('span','meta',t.meetingCount+' 条相关会议'));
 intro.append(E('h3','',t.title));
 if(t.description&&t.description!==t.title)paragraph(intro,t.description,'',t);
 a.append(intro);
 if(t.steps.length){
  const list=E('ol','topic-turns');
  for(const step of t.steps){
   const row=E('li');row.append(E('strong','',step.label));
   paragraph(row,step.text,'',{sourceIds:step.sourceIds,note:[step.detail,step.note].filter(Boolean).join(' ')});
   if(step.task&&step.task!==step.text)row.append(append(E('div','progress-task'),E('b','','关键任务'),E('span','',step.task)));
   list.append(row);
  }
  a.append(list);
 }
 tg.append(a);
}
themes.append(tg);respond(themes,notes.themes);
if(!tg.childElementCount)themes.append(P('当前记录还不足以归纳稳定的主题。','scope'));
if(A(d.recall).length&&d.themes.length){
 const game=E('aside','recall'),stage=E('div'),feedback=E('div');
 feedback.setAttribute('aria-live','polite');
 game.append(E('h3','','还记得吗？'),stage,feedback);
 themes.append(game);
 function ask(index){
  const item=d.recall[index];
  stage.replaceChildren(E('span','recall-step',sources.get(item.sourceIds[0]).date+(d.recall.length>1?'　'+(index+1)+' / '+d.recall.length:'')),P(item.question,'recall-question'));feedback.replaceChildren();
  const options=E('div','recall-options');
  stage.append(options);
  item.options.forEach((label,i)=>{
   const option=E('button','',label);option.type='button';
   option.onclick=()=>{
    const correct=i===item.answer;
    feedback.replaceChildren();
    options.querySelectorAll('button').forEach((b,n)=>{
     b.setAttribute('aria-pressed',String(n===i));
     if(correct)b.disabled=true;
    });
    if(!correct){feedback.append(P('再想想，还有别的选项。'));return}
    paragraph(feedback,'答对了！'+item.explanation,'',item);
    if(index+1<d.recall.length){
     const next=E('button','angle-next','下一题');next.type='button';
     next.onclick=()=>{ask(index+1);stage.querySelector('button').focus()};feedback.append(next);
    }
   };
   options.append(option);
  });
 }
 ask(0);
}
function shareIcon(button,label){
 button.type='button';
 button.title=label;
 button.setAttribute('aria-label',label);
 button.innerHTML='<svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3m-5 5 5-5 5 5M6 11H4v10h16V11h-2"/></svg>';
}
const duoThemes=[
 ['流墨','#f6f6f6','#161616','#414141','#090909'],
 ['涟漪','#e3f4f1','#063937','#087e78','#007975'],
 ['潮汐','#f2f5f7','#090b0e','#415e80','#101c28']
];
function duoTime(seconds){
 if(seconds<60)return [String(Math.max(1,Math.round(seconds))),'秒'];
 const minutes=Math.round(seconds/60);
 const result=[];
 if(minutes>=60)result.push(String(Math.floor(minutes/60)),'小时');
 if(minutes%60)result.push(String(minutes%60),'分钟');
 return result;
}
function duoStats(person){
 const {shared,seconds,replies,words,characters}=person.stats||{};
 const duration=s=>duoTime(s).join(' ');
 const totals=[person.count];
 if(shared)totals.push('会议共 '+duration(shared));
 const detail=[];
 if(seconds){
  const num=x=>x.toLocaleString('zh-CN');
  detail.push('彼此接话 '+num(replies)+' 次  ·  '+num(characters)+' 字  ·  '+num(words)+' 个词');
  const days=seconds/86400;
  const span=days<.001?'不到 0.001':'约 '+Number(days.toPrecision(2));
  detail.push('留给彼此 '+duration(seconds)+'，'+span+' 天。');
 }
 return [totals.join('  ·  '),...detail];
}
function duoPoster(person,index,compact,theme){
 const cv=E('canvas'),c=cv.getContext('2d'),W=compact?420:760;
 const [,paper,cream,accent,ink]=duoThemes[theme];
 const pad=compact?22:36,bodySize=compact?21:25,copyWidth=W-pad*2;
 function font(size,face='sans'){c.font=size+'px "Wrapped '+face+'",sans-serif'}
 font(bodySize);
 const lines=[];let line='';
 for(const ch of person.memory){
  if(c.measureText(line+ch).width>copyWidth-19&&!/[，。？！、；”]/.test(ch)){lines.push(line);line=''}
  line+=ch;
 }
 lines.push(line);
 const sentences=person.memory.match(/[^。！？]+[。！？]?/g);
 if(sentences?.length===lines.length&&sentences.every(t=>c.measureText(t).width<=copyWidth))lines.splice(0,lines.length,...sentences);
 if(person.dialogue){
  lines.length=0;
  for(const {name,text} of person.dialogue){
   let row=name+'  /  ';
   for(const ch of text){
    if(c.measureText(row+ch).width>copyWidth-18&&!/[，。？！、；”]/.test(ch)){lines.push(row);row=''}
    row+=ch;
   }
   lines.push(row);
  }
 }
 const base=(compact?254:299)-(person.topic?0:32),step=compact?33:39;
 const metrics=base+(lines.length-1)*step+40;
 const H=metrics+39;
 cv.width=W*3;cv.height=H*3;c.scale(3,3);
 function label(t,x,y,size,width,color=cream,face='sans'){
  font(size,face);
  while(c.measureText(t).width>width&&size>11)font(--size,face);
  c.fillStyle=color;c.fillText(t,x,y,width);
 }
 // Seeded projections of knotted ribbons. Preserve each particle's orbit across frames.
 let seed=7123+index*101;
 const random=()=>((seed=seed*16807%2147483647)/2147483647);
 const {cos,sin,PI}=Math,scale=compact ? .62 : 1;
 const points=[],kind=index%4;
 for(let i=0;theme!==2&&i<(compact?6800:11500);i++){
  const t=random()*2*PI,s=random()*2*PI;
  const spread=1+random()**9*2.4;
  const r=spread*(23+13*cos(3*t));
  const radius=108+45*cos(3*t)+r*cos(s);
  let x=radius*cos(2*t),y=radius*sin(2*t),z=57*sin(3*t)+r*sin(s);
  if(kind===1){x=174*cos(t)+r*cos(s);y=94*sin(2*t)+r*sin(s);z=77*sin(t)}
  if(kind===2){x=(129+r*cos(s))*cos(t);y=(129+r*cos(s))*sin(t);z=80*sin(4*t)+r*sin(s)}
  if(kind===3){x=150*sin(3*t)+r*cos(s);y=108*cos(2*t)+r*sin(s);z=96*cos(t)}
  points.push([x,y,z,t,s,spread,.95+random()**3*2.1]);
 }
 // Smoothly interpolate independent random targets, without a repeating timeline.
 const flows=Array.from({length:5},()=>[0,Math.random()*2-1]);
 let epoch=0;
 let leg={rising:true,from:.81,to:.125,start:0,end:1.7};
 if(theme===2&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
  leg.from=.65+.27*Math.random();leg.to=.06+.25*Math.random();leg.end=1.35+.85*Math.random();
 }
 // The same boundary clips both the water and the white glyphs.
 function tide(time,wind,lift,bend){
  // Segment endpoints are waterline positions measured from the top.
  while(time>=leg.end){
   const rising=!leg.rising;
   const target=rising ? .045+.36*Math.random() : .58+.38*Math.random();
   const start=leg.end+.1+.38*Math.random();
   leg={rising,from:leg.to,to:target,start,end:start+(rising?1.25:1.65)+Math.random()*1.25};
  }
  const progress=Math.max(0,(time-leg.start)/(leg.end-leg.start));
  const level=H*(leg.from+(leg.to-leg.from)*(.5-.5*cos(PI*progress)));
  // A steep leading face and secondary swells travelling at different speeds.
  function surface(u){
   const a=5.7*u+time*1.24+wind+index*.7;
   return level+scale*((30+8*bend)*(sin(a)-.22*cos(2*a))+
    11*sin(10*u-time*.89+lift)+4*sin(24*u+2*time)+1.2*sin(61*u-time*3)+.6*sin(113*u+time*4));
  }
  const water=new Path2D();
  water.moveTo(0,H);
  for(let x=0;x<=W;x++)water.lineTo(x,surface(x/W));
  water.lineTo(W,H);water.closePath();
  c.drawImage(type,0,0,W,H);
  c.save();c.clip(water);
  const sea=c.createLinearGradient(0,level-50,0,Math.max(level+60,H));
  sea.addColorStop(0,'#1d3040');sea.addColorStop(.35,'#101c28');sea.addColorStop(1,'#060b10');
  c.fillStyle=sea;c.fillRect(0,0,W,H);
  // Subsurface light follows the crest, with thinner receding foam trails.
  for(let j=0;j<12;j++){
   c.beginPath();
   for(let x=0;x<=W;x+=2){
    const u=x/W;
    const depth=j*(2.6+j*.52)*(1+.38*sin(9*u+time+j*.21)+.22*cos(17*u-time));
    c.lineTo(x,surface(u)+scale*depth);
   }
   c.strokeStyle='rgba(173,215,235,'+(.19/(1+j*.8))+')';
   c.lineWidth=scale*(1+j*.58);c.stroke();
  }
  c.fillStyle='#e2f5ff';
  for(const [u,v,speed,size] of foam){
   const x=(u+time*speed)%1;
   const depth=v*v*(54+32*cos(x*12-time+wind)+12*sin(28*x+time))+.5;
   c.globalAlpha=.72*(1-v)**2;
   c.fillRect(x*W,surface(x)+scale*depth,size,size);
  }
  c.globalAlpha=1;c.drawImage(white,0,0,W,H);c.restore();
 }
 function paint(time){
  const step=time/2.3;
  while(epoch<Math.floor(step)){
   for(const pair of flows){pair[0]=pair[1];pair[1]=Math.random()*2-1}
   epoch++;
  }
  const f=step-epoch,mix=f*f*(3-2*f);
  const [turn,bend,wind,lift,pulse]=flows.map(([a,b])=>a+(b-a)*mix);
  c.fillStyle=paper;c.fillRect(0,0,W,H);
  if(theme===2)return tide(time,wind,lift,bend);
  c.fillStyle=ink;
  const angle=.54+.32*turn+.12*sin(time*.61),ca=cos(angle),sa=sin(angle);
  const mid=compact?157:145;
  for(const [x,y,z,t,s,spread,size] of points){
   const clock=time*(.66+.19*spread+.13*cos(s));
   const drift=spread*(3+7*(spread-1));
   const h=y*ca-z*sa+drift*cos(clock+s)+lift*18;
   const l=x+drift*sin(clock*.86+t+s)+18*sin(clock+2*t)+wind*22;
   let px=W*.69+scale*((1.36+.15*pulse)*l+(.52+.25*bend)*h);
   let py=mid+scale*(.89*h-.42*l);
   if(theme===1){
    const u=t/(2*PI),v=s/(2*PI);
    px=W*u+scale*(10*sin(clock+s)+wind*12);
    py=mid+scale*(42+78*(v-.5)-104*u*u+45*sin(7*u+v*3-time*.83+bend+index)+
     28*sin(10*u-2*v+time*.45+turn)+drift*cos(clock+t)+lift*18);
   }
   const safe=Math.max(0,1-Math.abs(py-(compact?125:151))/30);
   const mask=Math.min(1,Math.max(0,(px/W-.59)*7))*Math.min(1,Math.max(0,((compact?base:metrics)-52-py)/40));
   c.globalAlpha=(.61+.25*sin(t*3+clock*.55+pulse)+.14*cos(s))*Math.max(safe*.32,mask*Math.max(0,Math.min(1,(base-py-16)/36)),.025)/spread;
   const d=size*(compact ? .78 : 1);
   c.fillRect(px,py,d,d);

  }
  c.globalAlpha=1;
  c.drawImage(type,0,0,W,H);
 }
 const muted=theme===2?cream:accent;
 const intro='这段时间，我的聊天搭子是'+person.alias+'。';
 label(intro,pad,compact?34:43,compact?21:26,copyWidth,cream);
 const {replies,seconds,shared}=person.stats;
 const clock=seconds||shared;
 const number=seconds?replies:person.sourceIds.length;
 const parts=[[seconds?'彼此接话':'一起开了',false],[number.toLocaleString('zh-CN'),true],[seconds?'次':'场会',false]];
 if(clock){
  parts.push([seconds?'，聊了':'，会议共',false]);
  duoTime(clock).forEach((token,i)=>parts.push([token,i%2===0]));
 }
 // Shrink the entire sentence together so counts keep their emphasis.
 const gap=compact?4:6;
 const sizes=parts.map(([,big])=>big?(compact?43:55):(compact?18:22));
 const natural=parts.reduce((sum,[text],i)=>{font(sizes[i]);return sum+c.measureText(text).width+gap},0);
 c.save();c.translate(pad,compact?93:116);
 const fit=Math.min(1,copyWidth/natural);c.scale(fit,fit);
 let x=0;
 parts.forEach(([text,big],i)=>{
  if(text.startsWith('，'))x-=gap;
  font(sizes[i]);c.fillStyle=big?cream:muted;c.fillText(text,x,0);x+=c.measureText(text).width+gap;
 });
 c.restore();
 const award=compact?164:204;
 const lead='你们获封';
 font(compact?16:19);
 const inset=c.measureText(lead).width+(compact?12:17);
 label(lead,pad,award-3,compact?16:19,inset,muted);
 label(person.duo||'默契搭档',pad+inset,award,compact?36:51,copyWidth-inset,cream,'serif');
 if(person.topic)label('常聊  /  '+person.topic,pad,award+34,compact?16:18,copyWidth,muted);
 lines.forEach((t,i)=>label(t,pad,base+i*step,bodySize,copyWidth,cream));
 label('数据来源于 Moonix',pad,H-23,compact?15:16,W-145,muted);
 const logo=document.querySelector('.brand-logo');
 if(logo?.naturalWidth){c.save();c.drawImage(logo,W-pad-78,H-41,78,78*logo.naturalHeight/logo.naturalWidth);c.restore()}
 const type=E('canvas');type.width=cv.width;type.height=cv.height;
 type.getContext('2d').drawImage(cv,0,0);
 let white,foam;
 if(theme===2){
  white=E('canvas');white.width=cv.width;white.height=cv.height;
  const mask=white.getContext('2d');
  mask.drawImage(type,0,0);mask.globalCompositeOperation='source-in';
  mask.fillStyle='#fff';mask.fillRect(0,0,cv.width,cv.height);
  foam=Array.from({length:Math.round(W*4)},()=>[random(),random(),.013+.035*random(),.5+1.4*random()]);
 }
 paint(theme===2&&matchMedia('(prefers-reduced-motion: reduce)').matches ? 1.22 : 0);
 return {cv,paint};
}
if(d.partners?.length){
 const people=d.partners,card=E('aside','companion'),head=E('div','companion-head');
 const title=E('h3','',people[0].title),picker=E('select'),preview=E('img','duo-art'),share=E('button','partner-share');
 picker.setAttribute('aria-label','选择搭档');picker.hidden=people.length<2;
 people.forEach((person,i)=>picker.add(new Option(person.alias,String(i))));
 let theme=0,page=0;
 const next=E('button','duo-next');
 next.onclick=()=>{page=(page+1)%(people[picker.selectedIndex].quotes.length+1);render()};
 const who=E('label','duo-who'),swatches=E('div','duo-colors');
 who.hidden=picker.hidden;who.append(picker);
 const buttons=duoThemes.map(([name,paper,text,color],i)=>{
  const button=E('button');
  button.title=name;button.setAttribute('aria-label',name);
  button.style.setProperty('--dot',color);
  button.onclick=()=>{theme=i;render()};
  swatches.append(button);return button;
 });
 append(head,title,next,who,swatches,share);append(card,head,preview);themes.append(card);
 const modal=E('dialog','duo-dialog'),close=E('button','','关闭'),image=E('img'),actions=E('div','duo-actions'),status=P('','meta');
 modal.setAttribute('aria-label','双人分享卡');document.body.append(modal);
 close.onclick=()=>modal.close();
 append(modal,append(E('div','duo-tools'),close),actions,status);
 let last='',art,visible=false,frame,previous=0,elapsed=0;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 function tick(now){
  if(now-previous>=40){
   elapsed+=Math.min(65,now-previous)/1900;previous=now;
   art.paint(elapsed);
  }
  frame=requestAnimationFrame(tick);
 }
 function sync(){
  cancelAnimationFrame(frame);
  if(visible&&art&&!modal.open&&!reduced.matches&&!document.hidden)frame=requestAnimationFrame(tick);
 }
 if(window.IntersectionObserver)new IntersectionObserver(([e])=>{visible=e.isIntersecting;sync()}).observe(card);
 reduced.addEventListener?.('change',sync);
 document.addEventListener('visibilitychange',sync);
 modal.onclose=sync;
 function render(force=false){
  const i=picker.selectedIndex,current=people[i];
  const p={...current,dialogue:current.quotes[page]};
  next.hidden=!current.quotes.length;
  next.textContent=(p.dialogue?'原话':'故事')+' '+(page+1)+'/'+(current.quotes.length+1)+' ↻';
  next.setAttribute('aria-label','换一段原话或故事');
  const compact=card.clientWidth<570,key=[i,compact,theme,page].join('-');
  if(!force&&last===key)return;
  last=key;
  buttons.forEach((button,n)=>button.setAttribute('aria-pressed',String(n===theme)));
  card.style.background=duoThemes[theme][1];card.style.color=duoThemes[theme][2];
  title.textContent=p.title;
  info(title,{...p,note:duoStats(p).join('\n')+(p.stats?.seconds?'\n只统计彼此直接接话的片段，重叠时间只算一次。':'')});
  shareIcon(share,'分享和'+p.alias+'的故事');
  preview.alt=['我的聊天搭子'+p.alias,...duoStats(p),'你们获封'+(p.duo||'默契搭档'),p.topic,p.dialogue?.map(r=>r.name+" "+r.text).join(" / ")||p.memory].filter(Boolean).join(' · ');
  art?.cv.remove();art=null;elapsed=0;
  try{
   art=duoPoster(p,i,compact,theme);
   preview.src=art.cv.toDataURL();
   art.cv.className='duo-live';art.cv.setAttribute('aria-hidden','true');
   card.append(art.cv);
  }catch{preview.removeAttribute('src')}
  sync();
 }
 picker.onchange=()=>{page=0;render()};
 render();document.fonts.ready.then(()=>render(true));
 if(window.ResizeObserver)new ResizeObserver(()=>render()).observe(card);
 share.onclick=()=>{
  if(art)preview.src=art.cv.toDataURL();
  const url=preview.getAttribute('src');
  actions.replaceChildren();image.remove();modal.showModal();sync();
  if(!url){status.textContent='请在系统浏览器中打开网页后保存。';return}
  const link=E('a','','保存图片');
  image.src=url;image.alt=preview.alt;actions.before(image);
  link.href=url;link.download='Moonix-duo-'+(picker.selectedIndex+1)+'.png';actions.append(link);
  status.textContent='也可以长按图片保存';
  const blob=new Blob([Uint8Array.from(atob(url.split(',')[1]),ch=>ch.charCodeAt(0))],{type:'image/png'});
  fileOptions(actions,blob,link.download,status);
 };
}
const ins=chapter('inspiration','我的碎碎念','','amber'),egg=E('div','egg'),eggLead=append(E('div','egg-lead'),E('h3','',d.inspiration.title),P(d.inspiration.description)),eggItems=E('div','egg-stories');A(d.inspiration.items).forEach(x=>{const item=append(E('article','egg-item'),E('time','meta',x.date));const title=E('h4','',x.title);info(title,x);append(item,title,P(x.description));eggItems.append(item)});append(egg,eggLead,eggItems.childElementCount?eggItems:null);ins.append(egg);respond(ins,notes.life);


function shareFooter(){
 const date=E('span','share-foot','截至 '+d.meta.cutoff);
 info(date,{note:[d.share?.caption||d.overview.caption,d.share?.note||d.overview.note].filter(Boolean).join('\n')});
 return date
}
// Keep the illuminated limb inside the crop.
let phase=.32,frame;
function motif(key,color,p=phase){
 const curve=(1-2*Math.abs(p))*32;
 return '<defs><linearGradient id="limb-'+key+'" x2="0" y2="1"><stop offset=".1" stop-color="'+color+'" stop-opacity=".08"/><stop offset=".28" stop-color="'+color+'"/><stop offset=".61" stop-color="'+color+'"/><stop offset=".9" stop-color="'+color+'" stop-opacity=".04"/></linearGradient></defs><g data-phase="'+p+'" transform="translate(82 28) scale(-1 1)" fill="url(#limb-'+key+')"><circle r="24" opacity=".15"/><path d="M0 -24A24 24 0 0 1 0 24C'+curve+' 24 '+curve+' -24 0 -24Z"/></g>';
}
function paintMoon(p){
 for(const [index,panel] of sharePanels.entries()) panel.querySelector('.motif').innerHTML='<svg aria-hidden="true" viewBox="58 2 48 52">'+motif(styleKey+index,styles[styleKey].accent,p)+'</svg>'
}
let moonSeen=false;
function changeMoon(key){
 moonSeen=true;
 stopColorHint();
 const choices=[.18,.32,.5,.72,.9,1].filter(v=>Math.abs(v-phase)>.38);
 const start=Number(sharePanels[shareIndex].querySelector('[data-phase]').dataset.phase);phase=choices[Math.floor(Math.random()*choices.length)];
 styleKey=key;updateShare();
 animateMoon(start);
}
function animateMoon(start,preview=false){
 cancelAnimationFrame(frame);
 if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
 const time=performance.now(),duration=preview?2400:1450;
 function tick(now){
  const t=Math.max(0,Math.min(1,(now-time)/duration));
  const eased=.5-.5*Math.cos(Math.PI*t);
  // Start at the visible crescent, then quietly return to it.
  const value=preview?start+.22*Math.sin(Math.PI*t)**2:start+(phase-start)*eased;
  paintMoon(t===1?phase:value);
  if(t<1)frame=requestAnimationFrame(tick)
 }
 tick(time)
}
const originals=A(d.myQuotes).map(q=>q.text);
const voices=[...A(d.voiceExtras),...A(d.myQuotes)];
if(voices.length){
 const reel=E('div','voice-reel'),stage=E('div','voice-stage'),controls=E('div','voice-buttons'),counter=E('span','meta');
 let pos=0;
 const up=E('button','','↑'),down=E('button','','↓');
 up.type=down.type='button';up.setAttribute('aria-label','上一句原话');down.setAttribute('aria-label','下一句原话');
 stage.setAttribute('aria-live','polite');
 function shift(delta){
  pos=(pos+delta+voices.length)%voices.length;
  stage.replaceChildren();
  const line=paragraph(stage,voices[pos].text,'voice-line',voices[pos]);
  counter.textContent=(pos+1)+' / '+voices.length;
  if(delta&&line.animate&&!matchMedia('(prefers-reduced-motion:reduce)').matches)
   line.animate([{transform:'translateY('+delta*70+'%)',opacity:0},{transform:'translateY(0)',opacity:1}],{duration:320,easing:'ease-out'});
 }
 up.onclick=()=>shift(-1);down.onclick=()=>shift(1);
 controls.append(up,counter,down);
 reel.append(append(E('div'),E('strong','meta','你说过的话'),stage));
 if(voices.length>1){
  reel.append(controls);
  reel.onkeydown=e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();shift(e.key==='ArrowDown'?1:-1)}};
  let y;
  stage.ontouchstart=e=>{y=e.touches[0].clientY};
  stage.ontouchend=e=>{const dy=y-e.changedTouches[0].clientY;if(Math.abs(dy)>28)shift(Math.sign(dy))};
 }
 shift(0);pc.append(reel);
}
const shareSection=chapter('share','分享给我的好朋友',''),toolbar=E('div','share-toolbar'),download=E('button','action','下载分享卡');download.type='button';const sharePanels=[],shareItems=[{label:'会议人格',code:d.persona.code,title:originals[0]||"",caption:d.persona.name}];const shareMetrics=[duration,audio].filter(Boolean);shareItems.forEach((x,i)=>{const panel=E('article','share');panel.id='share-panel-'+i;append(panel,append(E('div','share-top'),E('span','',d.meta.displayName),E('span','','数据来源于 Moonix')));if(x.code)panel.append(E('div','share-code',x.code));else panel.append(E('div','share-code','风格'));panel.append(E('p','share-edition',(d.meta.cutoff.match(/\d{4}/)?.[0]||'')+' · '+x.label));append(panel,E('h3','share-quote',x.title),P(x.caption,'share-caption'));const logo=document.querySelector('.brand-logo');if(logo){const img=E('img','share-logo');img.src=logo.src;img.alt='Moonix';panel.querySelector('.share-top').prepend(img)}const metrics=E('div','share-metrics');shareMetrics.forEach(m=>{const part=append(E('div'),E('div','value',m.value+(m.unit?' '+m.unit:'')),E('span','meta',m.label));metrics.append(part)});const heading=E('div','card-heading'),code=panel.querySelector('.share-code');
code.textContent=x.code||d.persona.name;
heading.append(code);if(x.code||i)heading.append(panel.querySelector('.share-caption'));else panel.querySelector('.share-caption').remove();
panel.insertBefore(heading,panel.querySelector('.share-quote'));
if(!i&&(notes.invite||notes.invites?.length))panel.append(P(notes.invites?.[0]||notes.invite,'share-invite'));
metrics.append(shareFooter());panel.append(metrics);panel.append(E('span','motif'));sharePanels.push(panel)});const shareIndex=0;shareIcon(download,'下载分享卡');toolbar.append(download);shareSection.append(...sharePanels);const downloadStatus=P('','feedback');downloadStatus.classList.add('share-status');downloadStatus.setAttribute('role','status');shareSection.append(downloadStatus);
const styles={forest:{label:'草木绿',bg:'#293e2b',ink:'#f3f3ea',accent:'#d8ef98',muted:'#d0dac6'},paper:{label:'纸白',bg:'#f4f0e7',ink:'#293e2b',accent:'#536b3e',muted:'#526148'},purple:{label:'暮紫',bg:'#e8dff0',ink:'#493653',accent:'#745489',muted:'#63516e'}};let styleKey='forest';const quotes=[...new Set(originals)];const savedQuotes=shareItems.map(()=>originals[0]||null);let selectedQuote=savedQuotes[0];const custom=E('div','share-customize'),swatches=E('div','share-swatches'),nextQuote=E('button','share-next');
swatches.setAttribute('role','group');swatches.setAttribute('aria-label','选择卡片配色');const colorButtons=[];
for(const [key,v] of Object.entries(styles)){const b=E('button','share-swatch');b.type='button';b.setAttribute('aria-label',v.label);b.title=v.label+' · 换个颜色，看看月相';b.dataset.style=key;b.style.setProperty('--swatch',v.bg);b.append(E('span'));b.addEventListener('click',()=>{changeMoon(key);downloadStatus.textContent='已换成'+v.label+'。'});swatches.append(b);colorButtons.push(b)}
nextQuote.type='button';nextQuote.setAttribute('aria-label','换一句描述');nextQuote.innerHTML='<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 9a7.5 7.5 0 0 0-13-3L3 9m0-5v5h5M5 15a7.5 7.5 0 0 0 13 3l3-3m0 5v-5h-5"/></svg>';nextQuote.title='换一句描述';
custom.append(nextQuote,swatches);const shareHead=shareSection.querySelector('.section-head');shareHead.append(custom,toolbar);
function fitQuotes(){
 for(const panel of sharePanels){
  const q=panel.querySelector('.share-quote');
  if(!q.clientWidth)continue;
  q.style.fontSize='';
  let size=parseFloat(getComputedStyle(q).fontSize);
  while(size>15&&q.scrollHeight>2*parseFloat(getComputedStyle(q).lineHeight)+1){
   size=Math.max(15,size-.5);
   q.style.fontSize=size+'px';
  }
 }
}
window.addEventListener('resize',fitQuotes);
document.fonts.ready.then(fitQuotes);
const updateShare=()=>{closePreview();savedQuotes[shareIndex]=selectedQuote;const c=styles[styleKey];colorButtons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.style===styleKey)));sharePanels.forEach((panel,i)=>{panel.dataset.style=styleKey;
panel.style.setProperty('--logo-filter',styleKey==='forest'?'invert(1)':'none');panel.style.setProperty('--share-bg',c.bg);panel.style.setProperty('--share-ink',c.ink);panel.style.setProperty('--share-accent',c.accent);panel.style.setProperty('--share-muted',c.muted);const text=savedQuotes[i]||shareItems[i].title;
panel.querySelector('.share-quote').textContent=text;
const invite=panel.querySelector('.share-invite');
if(invite)invite.textContent=notes.invites?.[originals.indexOf(text)]||notes.invite||''});cancelAnimationFrame(frame);paintMoon(phase);fitQuotes()};

function animateQuote(){
 const q=sharePanels[shareIndex].querySelector('.share-quote');
 if(!q.animate||matchMedia('(prefers-reduced-motion:reduce)').matches)return;
 q.getAnimations?.().forEach(a=>a.cancel());
 q.animate([{opacity:.24,transform:'translateY(9px)'},{opacity:1,transform:'none'}],{duration:420,easing:'cubic-bezier(.2,.8,.25,1)'});
 nextQuote.querySelector('svg').animate([{transform:'rotate(-100deg)'},{transform:'rotate(0deg)'}],{duration:380,easing:'ease-out'});
}
nextQuote.hidden=quotes.length<2;nextQuote.addEventListener('click',()=>{const now=selectedQuote||shareItems[shareIndex].title,index=quotes.indexOf(now);selectedQuote=quotes[(index+1)%quotes.length];updateShare();animateQuote();downloadStatus.textContent=selectedQuote});updateShare();

// Wait for the palette itself to be visible on short screens.
let hintObserver;
function stopColorHint(){
 hintObserver?.disconnect();
 swatches.classList.remove('hint-colors');
}
if('IntersectionObserver' in window){
 hintObserver=new IntersectionObserver(entries=>{
  if(entries.some(e=>e.intersectionRatio>=.9)){
   hintObserver.disconnect();
   swatches.classList.add('hint-colors');
  }
 },{threshold:.9});
 hintObserver.observe(swatches);
}
// Start when the card is actually in view, including embedded webviews.
function revealMoon(){
 const rect=sharePanels[shareIndex].getBoundingClientRect();
 if(!moonSeen&&(!rect.height||Math.min(innerHeight,rect.bottom)-Math.max(0,rect.top)<Math.min(rect.height,innerHeight)*.4))return;
 window.removeEventListener('scroll',revealMoon);
 window.removeEventListener('resize',revealMoon);
 if(moonSeen)return;
 moonSeen=true;
 animateMoon(phase,true);
}
window.addEventListener('scroll',revealMoon,{passive:true});
window.addEventListener('resize',revealMoon);
requestAnimationFrame(revealMoon);

// Freeze the rendered card, including viewport-dependent line breaks and grid tracks.
async function snapshotCard(panel){
 await document.fonts.ready;fitQuotes();
 cancelAnimationFrame(frame);paintMoon(phase);
 panel.querySelector('.share-quote').getAnimations?.().forEach(a=>a.finish());
 const {width,height}=panel.getBoundingClientRect(),copy=panel.cloneNode(true);
 const nodes=[copy,...copy.querySelectorAll('*')];
 [panel,...panel.querySelectorAll('*')].forEach((node,i)=>{
  if(node.closest('svg')&&node.tagName!=='svg')return;
  const css=getComputedStyle(node),out=nodes[i].style;
  for(const key of css)if(!key.startsWith('--'))out.setProperty(key,css.getPropertyValue(key));
  out.animation='none';out.transition='none';out.transform='none';
 });
 copy.style.margin='0';
 copy.querySelectorAll('button').forEach(b=>b.style.opacity='0');
 const fonts=E('style');fonts.textContent=document.getElementById('wrapped-fonts').textContent;
 copy.append(fonts);
 const canvas=document.createElement('canvas');
 canvas.width=Math.round(width*3);canvas.height=Math.round(height*3);
 const markup=new XMLSerializer().serializeToString(copy);
 const data='<svg xmlns="http://www.w3.org/2000/svg" width="'+canvas.width+'" height="'+canvas.height+'" viewBox="0 0 '+width+' '+height+'"><foreignObject width="100%" height="100%">'+markup+'</foreignObject></svg>';
 const image=new Image();
 await new Promise((resolve,reject)=>{
  image.onload=resolve;image.onerror=reject;
  image.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(data);
 });
 canvas.getContext('2d').drawImage(image,0,0);
 if(!canvas.getContext('2d').getImageData(canvas.width>>1,canvas.height>>1,1,1).data[3])throw Error('Empty image');
 const png=canvas.toDataURL('image/png');
 if(!png.startsWith('data:image/png'))throw Error();
 return png;
}
// WebViews can block SVG foreignObject or return a transparent bitmap.
// Reuse the live layout's line boxes and SVG path without serializing HTML.
function paintCard(panel){
 const rect=panel.getBoundingClientRect(),canvas=document.createElement('canvas');
 canvas.width=Math.round(rect.width*3);canvas.height=Math.round(rect.height*3);
 const ctx=canvas.getContext('2d'),style=getComputedStyle(panel);
 ctx.scale(3,3);
 if(ctx.roundRect){ctx.beginPath();ctx.roundRect(0,0,rect.width,rect.height,parseFloat(style.borderRadius)||0);ctx.clip()}
 ctx.fillStyle=style.backgroundColor;ctx.fillRect(0,0,rect.width,rect.height);
 const moon=panel.querySelector('.motif'),group=moon.querySelector('g'),matrix=group.getScreenCTM();
 const bounds=moon.getBoundingClientRect();
 ctx.save();ctx.beginPath();ctx.rect(bounds.left-rect.left,bounds.top-rect.top,bounds.width,bounds.height);ctx.clip();
 ctx.transform(matrix.a,matrix.b,matrix.c,matrix.d,matrix.e-rect.left,matrix.f-rect.top);
 const gradient=ctx.createLinearGradient(0,-24,0,24);
 for(const stop of moon.querySelectorAll('stop')){
  const opacity=Number(stop.getAttribute('stop-opacity')??1);
  gradient.addColorStop(stop.offset.baseVal,stop.getAttribute('stop-color')+Math.round(opacity*255).toString(16).padStart(2,'0'));
 }
 ctx.fillStyle=gradient;ctx.globalAlpha=.15;ctx.beginPath();ctx.arc(0,0,24,0,2*Math.PI);ctx.fill();
 ctx.globalAlpha=1;ctx.fill(new Path2D(group.querySelector('path').getAttribute('d')));ctx.restore();
 const logo=panel.querySelector('.share-logo');
 if(logo?.naturalWidth){
  const r=logo.getBoundingClientRect();
  ctx.save();ctx.filter=getComputedStyle(logo).filter;
  ctx.drawImage(logo,r.left-rect.left,r.top-rect.top,r.width,r.height);ctx.restore();
 }
 const walker=document.createTreeWalker(panel,NodeFilter.SHOW_TEXT),range=document.createRange();
 let node;
 while((node=walker.nextNode())){
  const el=node.parentElement;
  if(el.closest('button,svg,[hidden]')||!node.data.trim())continue;
  const css=getComputedStyle(el);
  ctx.font=css.fontWeight+' '+css.fontSize+' '+css.fontFamily;
  ctx.fillStyle=css.color;ctx.textBaseline='middle';
  let i=0;
  for(const ch of node.data){
   range.setStart(node,i);i+=ch.length;range.setEnd(node,i);
   const r=range.getBoundingClientRect();
   if(r.width&&ch.trim())ctx.fillText(ch,r.left-rect.left,r.top-rect.top+r.height/2);
  }
 }
 const png=canvas.toDataURL('image/png');
 if(!png.startsWith('data:image/png'))throw Error('PNG unavailable');
 return png;
}
function closePreview(){
 const box=shareSection.querySelector('.save-preview');
 if(box?.dataset.url)setTimeout(()=>URL.revokeObjectURL(box.dataset.url),60000);
 box?.remove();
}
download.addEventListener('click',async()=>{
 closePreview();
 const box=E('div','save-preview'),status=E('span','','正在生成 PNG…'),close=E('button','','关闭');
 status.setAttribute('role','status');close.type='button';
 close.onclick=()=>{closePreview();download.focus()};
 box.append(close,status);shareHead.after(box);
 const hint='请右键或长按图片保存。若没有保存选项，用系统浏览器打开 HTML。';
 let timer;
 try{
  const panel=sharePanels[shareIndex];
  let png;
  try{png=await Promise.race([snapshotCard(panel),new Promise((_,reject)=>{
   timer=setTimeout(()=>reject(Error('timeout')),3500);
  })])}catch{
   if(!box.isConnected)return;
   png=paintCard(panel);
  }
  if(!box.isConnected)return;
  const link=E('a','','保存 PNG'),preview=new Image();
  link.download='Moonix-'+shareItems[shareIndex].label+'.png';
  const bytes=Uint8Array.from(atob(png.split(',')[1]),c=>c.charCodeAt(0));
  const blob=new Blob([bytes],{type:'image/png'});
  try{link.href=box.dataset.url=URL.createObjectURL(blob)}catch{link.href=png}
  preview.alt='分享卡预览';preview.src=png;
  status.textContent='没看到下载？可右键或长按图片保存。';
  const actions=E('div','save-actions');
  actions.append(link);
  box.append(actions,preview);
  function option(label,run){
   const button=E('button','',label);button.type='button';
   button.onclick=async()=>{
    try{await run()}catch(e){status.textContent=e.name==='AbortError'?'已取消保存。':hint}
   };
   actions.append(button);
  }
  fileOptions(actions,blob,link.download,status);
  link.onclick=()=>{status.textContent='若未开始下载，可长按或右键保存下方图片。'};
  if(window.ClipboardItem&&navigator.clipboard?.write)option('复制图片',async()=>{
   await navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);
   status.textContent='图片已复制，可以直接粘贴。';
  });
  try{link.click()}catch{status.textContent=hint}
  box.scrollIntoView({block:'nearest'});
 }catch{
  if(!box.isConnected)return;
  status.textContent='当前窗口限制了图片导出。下方已显示完整卡片，可直接截图。';
  sharePanels[shareIndex].scrollIntoView({block:'center'});
 }
 finally{clearTimeout(timer)}
});

const end=chapter('closing','To be continued','','green');
const letter=E('article','personal-letter'),closing=d.closing||{};
letter.append(P('亲爱的'+(d.meta.demo?'你':d.meta.displayName||'你')+'，','salutation'));
for(const block of d.letterBlocks){
 const source=block.field==='response'?closing:closing[block.field];
 const cls=block.field==='quote'?'letter-quote':block.field==='message'?'letter-wish':'';
 paragraph(letter,block.text,cls,block.last&&typeof source==='object'?source:null);
}
letter.append(P('一直听你说的 Moonix','signature'));end.append(letter);

if(sources.size){const list=E('details','source-list');list.append(E('summary','','记录索引 · '+sources.size+' 条'));sources.forEach(x=>append(list,append(E('article'),E('time','meta',x.date),E('h4','',x.title),P(x.excerpt))));root.append(list)}
// Combined source popover. Touch opens only on click, never before pointer-up.
const note=E('aside','note-panel');note.hidden=true;document.body.append(note);let owner=null,timer;const touch=()=>matchMedia('(hover: none) and (pointer: coarse)').matches&&innerWidth<=1024;
function closeNote(){clearTimeout(timer);if(owner){owner.setAttribute('aria-expanded','false');owner.removeAttribute('aria-describedby')}owner=null;note.hidden=true}
function openNote(button){clearTimeout(timer);if(owner&&owner!==button){owner.setAttribute('aria-expanded','false');owner.removeAttribute('aria-describedby')}owner=button;const x=noteStore.get(button);if(!x)return;note.replaceChildren();note.id='wrapped-note';note.classList.toggle('touch-sheet',touch());note.setAttribute('role',touch()?'dialog':'tooltip');note.setAttribute('aria-label','来源与说明');if(touch()){const top=append(E('div','note-toolbar'),E('strong','','来源与说明')),close=E('button','','关闭');close.type='button';close.setAttribute('aria-label','关闭来源与说明');close.addEventListener('click',closeNote);top.append(close);note.append(top)}if(x.note){note.append(E('h3','','补充说明'));x.note.split(/\n+/).filter(Boolean).forEach(line=>note.append(P(line)))}if(x.ids.length){note.append(E('h3','','引用来源 · '+x.ids.length+' 条'));x.ids.forEach(id=>{const source=sources.get(id);append(note,append(E('article','note-source'),E('time','meta',source.date),E('h4','',source.title),P(source.excerpt)))})}note.hidden=false;button.setAttribute('aria-expanded','true');button.setAttribute('aria-describedby',note.id);if(!touch()){const r=button.getBoundingClientRect();note.style.left=Math.max(16,Math.min(innerWidth-note.offsetWidth-16,r.left-12))+'px';note.style.top=Math.max(12,Math.min(innerHeight-note.offsetHeight-12,r.bottom+9))+'px'}}
document.addEventListener('click',ev=>{const b=ev.target.closest('.info,.time-mark');if(b){ev.preventDefault();openNote(b)}else if(!note.contains(ev.target))closeNote()},true);document.addEventListener('pointerover',ev=>{if(ev.pointerType==='mouse'){const b=ev.target.closest('.info,.time-mark');if(b)openNote(b)}});document.addEventListener('pointerout',ev=>{if(ev.pointerType==='mouse'&&ev.target.closest('.info,.time-mark'))timer=setTimeout(()=>{if(!note.matches(':hover'))closeNote()},180)});note.addEventListener('pointerenter',ev=>{if(ev.pointerType==='mouse')clearTimeout(timer)});note.addEventListener('pointerleave',ev=>{if(ev.pointerType==='mouse')timer=setTimeout(closeNote,180)});document.addEventListener('focusin',ev=>{if(!touch()&&ev.target.matches('.info,.time-mark'))openNote(ev.target)});document.addEventListener('keydown',ev=>{if(ev.key==='Escape')closeNote()});addEventListener('scroll',()=>{if(!touch()){if(owner&&(owner.matches(':hover')||owner===document.activeElement))openNote(owner);else closeNote()}},{passive:true});
// Track vertical travel independently of the selected chapter and horizontal tab scrolling.
const compactNav=matchMedia('(max-width: 1023px), (pointer: coarse)');
let navAnchor=0;
function updateNavVisibility(){
 const y=Math.max(0,Math.min(scrollY,document.documentElement.scrollHeight-innerHeight));
 const hidden=nav.classList.contains('nav-away');
 if(!compactNav.matches||y<=8||nav.previousElementSibling.getBoundingClientRect().bottom>0){
  nav.classList.remove('nav-away');
  navAnchor=y;
  return;
 }
 navAnchor=hidden?Math.max(navAnchor,y):Math.min(navAnchor,y);
 if(hidden?navAnchor-y>=10:y-navAnchor>=24){
  nav.classList.toggle('nav-away',!hidden);
  navAnchor=y;
 }
}
nav.addEventListener('focusin',()=>{
 nav.classList.remove('nav-away');
 navAnchor=scrollY;
});
let activeId=null,pending=false;function updateChapter(){pending=false;updateNavVisibility();let active=null;for(const s of chapters){if(s.getBoundingClientRect().top<=140)active=s;else break}if(innerHeight+scrollY>=document.documentElement.scrollHeight-2)active=chapters.at(-1);const id=active?.id||null;if(id===activeId)return;activeId=id;for(const a of nav.children){if(a.hash==='#'+id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')}const a=nav.querySelector('[aria-current]');if(a){const r=a.getBoundingClientRect(),n=nav.getBoundingClientRect();if(r.left<n.left||r.right>n.right)nav.scrollLeft+=r.left-n.left-(n.width-r.width)/2}}addEventListener('scroll',()=>{if(!pending){pending=true;requestAnimationFrame(updateChapter)}},{passive:true});addEventListener('resize',updateChapter);updateChapter();
document.querySelector('.reading-summary')?.remove();
const music=document.getElementById('canon'),toggle=E('button','music');
toggle.type='button';
printButton.before(toggle);
music.volume=.42;
function syncMusic(){
 const playing=!music.paused&&!music.error;
 toggle.title=music.error?'当前浏览器无法播放音乐':(playing?'暂停':'播放')+'《D 大调卡农》';
 toggle.setAttribute('aria-label',toggle.title);
 toggle.setAttribute('aria-pressed',String(playing));
 toggle.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M8 17V6l12-3v11M8 9l12-3"/><ellipse cx="5" cy="17.5" rx="3" ry="2.5"/><ellipse cx="17" cy="14.5" rx="3" ry="2.5"/>'+(playing?'':'<path d="M3 3l18 18" stroke="var(--paper)" stroke-width="5"/><path d="M3 3l18 18"/>')+'</svg>';
}
for(const event of ['playing','pause','error'])music.addEventListener(event,syncMusic);
let automatic=true;
async function startMusic(){
 try{await music.play();automatic=false}catch{}
 syncMusic();
}
function retryMusic(e){
 if(automatic&&music.paused&&!toggle.contains(e.target)&&e.isTrusted)startMusic();
}
for(const event of ['touchend','click','keydown']){
 document.addEventListener(event,retryMusic,{capture:true,passive:true});
}
document.addEventListener('WeixinJSBridgeReady',()=>{
 if(automatic&&music.paused)startMusic();
},{once:true});
toggle.onclick=()=>{
 automatic=false;
 if(music.paused)startMusic();else music.pause();
};
syncMusic();
startMusic();
})();
