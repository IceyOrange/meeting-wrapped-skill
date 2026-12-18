// Pipe a single meeting's ordered transcript in as JSON. Never emit dialogue.
const fs=require('node:fs')
const segmenter=new Intl.Segmenter('zh-CN',{granularity:'word'})
function stats(rows){
 const used=new Set()
 let replies=0,characters=0,words=0,seconds=0,end=0
 for(let i=0;i<rows.length;i++){
  const r=rows[i],prev=rows[i-1]
  if(!['self','partner','other'].includes(r.role)||typeof r.text!=='string'||
     !(Number.isFinite(r.start)&&Number.isFinite(r.end)&&r.start>=0&&r.end>r.start)||
     (prev&&r.start<prev.start))throw Error('Expected ordered turns in seconds')
  if(prev&&r.reply===true&&r.role!=='other'&&prev.role!=='other'&&prev.role!==r.role&&
     r.text.trim()&&prev.text.trim()){
   replies++
   used.add(i-1);used.add(i)
  }
 }
 for(const i of used){
  const r=rows[i]
  characters+=(r.text.match(/[\p{L}\p{N}]/gu)||[]).length
  for(const part of segmenter.segment(r.text))if(part.isWordLike)words++
  seconds+=Math.max(0,r.end-Math.max(r.start,end))
  end=Math.max(end,r.end)
 }
 return {replies,characters,words,seconds:Math.round(seconds*1000)/1000}
}
if(require.main===module)console.log(JSON.stringify(stats(JSON.parse(fs.readFileSync(0,'utf8')))))
module.exports=stats
