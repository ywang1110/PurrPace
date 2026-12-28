const {Tracker,dayKey}=require('../app/tracker.js'),A=require('assert'),T0=+new Date(2026,11,28,9);
const run=(t,from,sec,idleFn,o={})=>{const ev=[];for(let s=5;s<=sec;s+=5){const r=t.tick(from+s*1000,idleFn(s),o.locked);if(r){ev.push([s,r]);if(o.ans!==undefined&&r!='dismiss')t.answer(from+s*1000,r,o.ans)}}return ev};
const near=(a,b,e,m)=>A(Math.abs(a-b)<=e,`${m}: ${a} vs ${b}`);
let t=new Tracker();t.setTag('工作');t.tick(T0,0);
let ev=run(t,T0,3600,()=>1,{ans:true});console.log(ev);near(t.day(T0).tags.工作,3600,5,'busy hour');A.deepEqual(ev.map(e=>e[1]),['stand','water']);
// 2 min thinking counts, 20 min away does not
t=new Tracker();t.setTag('学习');t.tick(T0,0);run(t,T0,600,()=>1);run(t,T0+600e3,120,s=>s);run(t,T0+720e3,60,()=>1);near(t.day(T0).total,780,5,'thinking');
run(t,T0+780e3,295,s=>s);A.equal(t.tag,'学习');run(t,T0+1075e3,905,s=>s+295);A.equal(t.tag,null,'ended by itself');near(t.day(T0).total,780,5,'away');A.equal(t.sat,0);A(t.dry>700);
// lock and sleep
run(t,T0+1980e3,600,()=>1,{locked:true});near(t.day(T0).total,780,5,'lock');t.tick(T0+9000e3,0);near(t.day(T0).total,780,5,'sleep');
// no tag: only the total grows
t.setTag(null);t.last=T0;run(t,T0,100,()=>0);near(t.day(T0).total,880,6,'untagged');near(t.day(T0).tags.学习,780,5,'tag same');
// snooze returns in 10 min; break while asked counts as standing
t=new Tracker();t.setReminder('water',false,60);t.tick(T0,0);ev=run(t,T0,3000,()=>1);A.equal(ev[0][0],3000);t.answer(T0,'stand',false);ev=run(t,T0+3000e3,900,()=>1);console.log(ev);A.equal(ev[0][0],600);ev=run(t,T0+3900e3,400,s=>s);A.deepEqual(ev,[[300,'dismiss']]);A.equal(t.day(T0).stand,1);
// midnight, tags, save/load
t=new Tracker();const M=+new Date(2026,11,28,23,59);t.tick(M,0);run(t,M,120,()=>0);A.equal(Object.keys(t.days).length,2);
A(t.addTag(' SQL '));A(!t.addTag('SQL'));t.setTag('SQL');t.removeTag('SQL');A.equal(t.tag,null);
const u=new Tracker(JSON.parse(JSON.stringify(t)));A.equal(u.summary(M+120e3).week.length,7);A.deepEqual(u.days,t.days);
// ticking every second: the shown time moves each second, also while nobody touches the keyboard, and is taken back when the tag ends after 5 minutes away
t=new Tracker();t.setTag('工作');t.tick(T0,0);const seen=[];for(let s=1;s<=290;s++){t.tick(T0+s*1000,s<5?0:s-5);seen.push(t.summary(T0+s*1000).today.tags.工作)}
A.deepEqual(seen,seen.map((_,i)=>i+1));A(t.summary(T0+290e3).running);for(let s=291;s<=320;s++)t.tick(T0+s*1000,s-5);
let v=t.summary(T0+320e3);A(!v.running);A.equal(v.tag,null);near(v.today.tags.工作,6,2,'taken back');A.equal(v.today.tags.工作,t.day(T0).tags.工作);
// after the end nothing is added to the tag, however busy the computer is, until the user starts again
run(t,T0+320e3,600,()=>0);near(t.day(T0).tags.工作,6,2,'not restarted');near(t.day(T0).total,606,8,'total');
// ending by hand: quiet reading just before the click counts, the phone call after it does not
t=new Tracker();t.setTag('学习');t.tick(T0,0);run(t,T0,100,()=>0);run(t,T0+100e3,120,s=>s);t.setTag(null);near(t.day(T0).tags.学习,220,5,'by hand');run(t,T0+220e3,300,()=>0);near(t.day(T0).tags.学习,220,5,'call not counted');
// a short lock pauses, a long one or sleep ends
t.setTag('学习');run(t,T0+520e3,200,()=>0,{locked:true});A.equal(t.tag,'学习');run(t,T0+720e3,105,()=>0,{locked:true});A.equal(t.tag,null);t.setTag('学习');t.tick(T0+9000e3,0);A.equal(t.tag,null);
console.log('all ok');
