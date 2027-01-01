const startTime = {ms:0};
$("grid").addEventListener("focusin", () => { if (!startTime.ms) startTime.ms = Date.now(); });
setInterval(() => {
  if (!startTime.ms) return;
  const t = Math.floor((Date.now()-startTime.ms)/1000);
  $("timer").textContent = [Math.floor(t/60),t%60].map(x=>String(x).padStart(2,"0")).join(":");
},500);
$("reset").addEventListener("click", () => {
  if ($("status").textContent === "Grid cleared.") {
    startTime.ms=0;
    $("timer").textContent="00:00";
  }
});
$("check").addEventListener("click", () => {
  if ($("status").textContent.startsWith("Solved!")) startTime.ms = 0;
});
$("hint").onclick = () => {
  const idx = active.path.findIndex((i,n) => cells.get(i).value !== active.answer[n]);
  if (idx < 0) { $("status").textContent="This answer is correct."; return; }
  const c=cells.get(active.path[idx]);
  c.value=active.answer[idx];
  c.classList.remove("bad");
  c.focus();
  $("status").textContent="Revealed letter "+(idx+1)+" of "+active.id+".";
};
for (const word of words) {
  const li=document.createElement("li"), link=document.createElement("a");
  link.href=word.source.url;
  link.target="_blank";
  link.rel="noreferrer";
  link.textContent=word.id+" · "+word.source.title+" ↗";
  li.append(link);
  $("sources").append(li);
}
const readerNames = ["Sports fan","Entertainment fan","Current affairs fan"];
readerNames.forEach((name,i)=>$("reader").add(new Option(name,i)));
let pointer=0, playback=null;
const currentPlay = () => puzzle.plays[$("reader").selectedIndex];
const squares = Array.from(puzzle.grid.join(""), ch => {
  const el=document.createElement("span");
  if (ch!=="#") el.className="white";
  $("mini").append(el);
  return el;
});
function pause() { clearInterval(playback); playback=null; $("auto").textContent="Play"; }
function draw() {
  const play=currentPlay();
  squares.forEach(el=>{el.textContent="";el.classList.remove("fresh","miss");});
  let count=0, streak=0;
  $("move").textContent="Ready for the first clue.";
  play.attempts.slice(0,pointer).forEach((a,n)=>{
    const w=words.find(x=>x.id===a.word), ok=a.guess===w.answer;
    if (ok) { count++; streak=0; } else streak++;
    w.path.forEach((i,j)=>{
      if(ok) squares[i].textContent=w.answer[j];
      if(n===pointer-1) squares[i].classList.add(ok?"fresh":"miss");
    });
    $("move").textContent=w.id+" · "+w.clue+" — "+(a.guess || "No guess")+(ok?" ✓":" ✗");
  });
  const end = pointer===play.attempts.length;
  $("tally").textContent=count+" solved · "+streak+" consecutive misses"+(end?(play.gave_up?" · Gave up":" · Finished"):"");
  $("back").disabled=!pointer;
  $("forward").disabled=end;
  if(end) {pause(); $("auto").textContent="Replay";}
}
$("reader").onchange=()=>{pause();pointer=0;draw();};
$("forward").onclick=()=>{pause();pointer++;draw();};
$("back").onclick=()=>{pause();pointer--;draw();};
$("auto").onclick=()=>{
  if(playback){pause();return;}
  if(pointer===currentPlay().attempts.length) pointer=0;
  $("auto").textContent="Pause";
  playback=setInterval(()=>{pointer++;draw();},1800);
  pointer++;draw();
};
draw();
for(const row of archive.rows) {
  const tr=$("scores").insertRow();
  if(row.puzzle_id==="final-1") tr.className="divider";
  tr.insertCell().textContent=shortDate(row.day);
  for(const score of Object.values(row.scores)){
    const cell=tr.insertCell();
    cell.textContent=score;
    if(score>=5 && score<=6) cell.className="hit";
  }
  tr.insertCell().textContent=row.details.length;
}
const hits=rows=>rows.reduce((sum,r)=>sum+r.hits,0);
$("finding").textContent="With the adaptive creator, "+
  hits(archive.rows.slice(0,5))+" of 15 training plays and "+hits(archive.rows.slice(5))+
  " of 9 unseen plays landed on target. The same readers with a fixed one-detail request scored "+
  hits(archive.baseline.slice(0,5))+" of 15 and "+hits(archive.baseline.slice(5))+" of 9 respectively. "+
  (archive.baseline.slice(5).every(r=>r.same_grid)?"The two policies chose identical final grids.":"");
