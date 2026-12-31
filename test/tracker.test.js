const {Tracker,dayKey}=require('../app/tracker.js'),A=require('assert'),T0=+new Date(2026,11,28,9);
const run=(t,from,sec,idleFn,o={})=>{const ev=[];for(let s=5;s<=sec;s+=5){const r=t.tick(from+s*1000,idleFn(s),o.locked);if(r){ev.push([s,r]);if(o.ans!==undefined&&r!='dismiss')t.answer(from+s*1000,r,o.ans)}}return ev};
const near=(a,b,e,m)=>A(Math.abs(a-b)<=e,`${m}: ${a} vs ${b}`);
let t=new Tracker();t.setTag('工作');t.tick(T0,0);
let ev=run(t,T0,3600,()=>1,{ans:true});console.log(ev);near(t.day(T0).tags.工作,3600,5,'busy hour');A.deepEqual(ev,[[3000,'stand'],[3600,'water']]);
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

// every start opens a new stretch from zero; the total keeps adding up; stopped stretches stay in the list
t=new Tracker();t.tick(T0,0);t.setTag('学习',T0);run(t,T0,600,()=>0);near(t.summary(T0+600e3).seg.sec,600,1,'first');t.setTag(null,T0+600e3);A.equal(t.summary(T0+600e3).seg,null);
run(t,T0+600e3,300,()=>0);t.setTag('学习',T0+900e3);A.equal(t.summary(T0+900e3).seg.sec,0);run(t,T0+900e3,60,()=>0);v=t.summary(T0+960e3);near(v.seg.sec,60,1,'second');near(v.today.tags.学习,660,1,'total');A.equal(v.log.length,1);near(v.log[0].sec,600,1,'kept');
// starting between two ticks: the part of the second before the click is not counted
t.setTag(null,T0+960e3);t.setTag('学习',T0+960700);t.tick(T0+961e3,0);near(t.summary(T0+961e3).seg.sec,.3,.01,'from the click');t.setTag(null,T0+961e3);A.equal(t.day(T0).log.length,2,'a stretch under a second is dropped');t.setTag('学习',T0+961e3);run(t,T0+961e3,60,()=>0);
// a restart carries the stretch on when quick, and files it otherwise
let r=new Tracker(JSON.parse(JSON.stringify(t)));r.resume(true);near(r.summary(T0+1021e3).seg.sec,60,1,'resumed');r=new Tracker(JSON.parse(JSON.stringify(t)));r.resume(false);A.equal(r.tag,null);A.equal(r.summary(T0+1021e3).log.length,3);
// standing and water both count from the start of the stretch, whatever came before, and are asked separately
t=new Tracker();t.tick(T0,0);run(t,T0,1200,()=>0);t.setTag('学习',T0+1200e3);ev=run(t,T0+1200e3,3600,()=>0,{ans:true});A.deepEqual(ev,[[3000,'stand'],[3600,'water']]);
t=new Tracker();t.tick(T0,0);t.setTag('学习',T0);ev=run(t,T0,3700,()=>0);A.deepEqual(ev,[[3000,'stand'],[3600,'water']],'an ignored stand reminder does not block water');t.answer(T0+3700e3,'water',true);ev=run(t,T0+3700e3,60,()=>0);A.deepEqual(ev,[[5,'stand']],'and comes back');t.answer(T0+3760e3,'stand',true);r=new Tracker(JSON.parse(JSON.stringify(t)));r.resume(true);ev=run(r,T0+3760e3,3700,()=>0,{ans:true});near(ev[0][0],3005,6,'next stand after a restart');near(ev[1][0],3545,10,'next water');
// a new start during a reminder begins again
t.asking='stand';t.setTag('工作',T0+3800e3);A.equal(t.asking,null);A.equal(t.dry,0);
// away for 5 minutes: the stretch ends where the input ended
t=new Tracker();t.tick(T0,0);t.setTag('学习',T0);run(t,T0,100,()=>0);run(t,T0+100e3,400,s=>s);v=t.summary(T0+500e3);A.equal(v.seg,null);near(v.log[0].sec,100,6,'auto end');near((v.log[0].end-T0)/1000,100,6,'end time');
// paused by hand: neither the stretch nor its reminders move, and being away does not end it; going on continues the same stretch
t=new Tracker();t.tick(T0,0);t.setTag('学习',T0);run(t,T0,600,()=>0);t.hold(true,T0+600500);ev=run(t,T0+600e3,3600,()=>0);A.deepEqual(ev,[]);run(t,T0+4200e3,1200,s=>s);v=t.summary(T0+5400e3);near(v.seg.sec,600.5,.01,'held');A(v.held);near(v.today.tags.学习,600.5,.01,'tag held');A(v.today.total>4100);
r=new Tracker(JSON.parse(JSON.stringify(t)));r.resume(false);A(r.held);near(r.summary(T0+5400e3).seg.sec,600.5,.01,'held over a restart');
run(t,T0+5400e3,5,()=>0);t.hold(false,T0+5405e3);ev=run(t,T0+5405e3,2500,()=>0);A.equal(ev[0][1],'stand');near(ev[0][0],2400,6,'stand after going on');v=t.summary(T0+7905e3);A.equal(v.log.length,0);near(v.seg.sec,3100,3,'same stretch');
t.hold(true,T0+7905e3);t.setTag(null,T0+7910e3);A(!t.held);near(t.day(T0).log[0].sec,3100,3,'ended while held');t.hold(true);A(!t.held);
console.log('all ok');
