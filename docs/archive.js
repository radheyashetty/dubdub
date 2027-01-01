const selected = Number(new URLSearchParams(location.search).get("edition"));
const puzzle = archive.finals[selected - 1] || archive.finals[0];
function shortDate(day) {
  return new Date(day+"T12:00:00Z").toLocaleDateString("en-GB", {day:"numeric",month:"short",timeZone:"UTC"});
}
archive.finals.forEach((entry,i) => {
  const a = document.createElement("a");
  a.href="?edition="+(i+1);
  a.textContent=shortDate(entry.news_date);
  if (entry===puzzle) a.setAttribute("aria-current","page");
  document.getElementById("dates").append(a);
});
document.title = shortDate(puzzle.news_date)+" · Crosspress";
