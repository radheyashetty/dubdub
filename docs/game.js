const $ = id => document.getElementById(id);
const words = puzzle.words;
const cells = new Map();
let active = words[0];
for (const w of words) {
  w.path = Array.from(w.answer, (_, i) =>
    (w.row - 1) * 9 + w.col - 1 + i * (w.direction === "down" ? 9 : 1));
}
for (let i = 0; i < 81; i++) {
  const label = document.createElement("label");
  $("grid").append(label);
  const entries = words.filter(w => w.path.includes(i));
  if (!entries.length) continue;
  const input = document.createElement("input");
  input.autocomplete = "off";
  input.setAttribute("aria-label", entries.map(w => w.id + " letter " + (1+w.path.indexOf(i))).join(", "));
  cells.set(i, input);
  label.append(input);
  const start = entries.find(w => w.path[0] === i);
  if (start) {
    const num = document.createElement("small");
    num.textContent = start.id.slice(0,-1);
    label.append(num);
  }
  input.onpointerdown = () => {
    if (document.activeElement === input) choose(entries.find(w => w !== active) || active, i);
  };
  input.onfocus = () => {
    if (!entries.includes(active)) choose(entries[0], i);
  };
  input.onclick = () => input.select();
  input.oninput = () => {
    input.value = input.value.toUpperCase().replace(/[^A-Z]/g,"").slice(-1);
    input.classList.remove("bad");
    $("status").textContent = [...cells.values()].filter(c => c.value).length + " of " + cells.size + " squares filled";
    const next = active.path[active.path.indexOf(i)+1];
    if (input.value && next !== undefined) cells.get(next).focus();
  };
  input.onkeydown = e => {
    if (e.key === "Backspace" && !input.value) {
      const prev = cells.get(active.path[active.path.indexOf(i)-1]);
      if (prev) { e.preventDefault(); prev.focus(); prev.value = ""; prev.oninput(); }
    }
    if (e.key === "Enter") { e.preventDefault(); step(1); }
    const delta = {ArrowUp:-9,ArrowDown:9,ArrowLeft:-1,ArrowRight:1}[e.key];
    if (delta) {
      e.preventDefault();
      const word = entries.find(w => w.direction === (Math.abs(delta) === 9 ? "down" : "across"));
      if (word) choose(word, word.path.includes(i+delta) ? i+delta : i);
    }
  };
}
for (const dir of ["across","down"]) {
  const title = document.createElement("h2");
  title.textContent = dir === "across" ? "Across" : "Down";
  $("clues").append(title);
  for (const w of words.filter(w => w.direction === dir)) {
    const btn = document.createElement("button");
    const number = document.createElement("b");
    number.textContent = w.id.slice(0,-1);
    btn.append(number, w.clue.split(" · “")[0] + " (" + w.answer.length + ")");
    btn.setAttribute("aria-label", w.id+" "+w.clue+" ("+w.answer.length+")");
    btn.onclick = () => choose(w);
    w.btn = btn;
    $("clues").append(btn);
  }
}
function choose(word, pos = word.path.find(i => !cells.get(i).value) ?? word.path[0], focus=true) {
  active = word;
  $("active").textContent = word.id + " · " + word.clue;
  for (const w of words) w.btn.classList.toggle("on", w === word);
  cells.forEach((c,i) => c.classList.toggle("on", word.path.includes(i)));
  if (focus) cells.get(pos).focus();
}
function step(d) { choose(words[(words.indexOf(active)+d+words.length)%words.length]); }
$("next").onclick = () => step(1);
$("prev").onclick = () => step(-1);
$("check").onclick = () => {
  let wrong=0, empty=0;
  cells.forEach((c,i) => {
    const bad = c.value !== "" && c.value !== puzzle.grid[Math.floor(i/9)][i%9];
    c.classList.toggle("bad", bad);
    if (bad) wrong++;
    if (!c.value) empty++;
  });
  $("status").textContent = wrong || empty ? wrong + " incorrect · " + empty + " empty" : "Solved! All eight answers are correct.";
};
$("reset").onclick = () => {
  if ([...cells.values()].some(c=>c.value) && !confirm("Clear all letters?")) return;
  cells.forEach(c => {c.value="";c.classList.remove("bad");});
  $("status").textContent="Grid cleared.";
  choose(words[0]);
};
choose(active, undefined, false);
