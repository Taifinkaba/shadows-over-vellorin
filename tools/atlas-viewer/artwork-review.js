const controls = Object.fromEntries(["query", "collection", "species", "priority", "status"]
  .map(key => [key, document.getElementById(`art-${key}`)]));
const gallery = document.getElementById("gallery");
const count = document.getElementById("art-count");
const candidate = "quality-reviewed-candidate";
const collectionNames = {
  I:"Crossroads Company", II:"Ashvale Legacy", III:"Dragons of Vellorin", IV:"Recurring Allies",
  V:"Underworld", VI:"Thornroot and Regional Professionals", VII:"DSI Academy",
  VIII:"Animals, Spirits and Constructs", IX:"Remaining Named Population",
};
const statusNames = {
  [candidate]:"Awaiting review", "approved-reference":"Approved", "existing-gallery":"Historical gallery",
  duplicate:"Duplicate", rejected:"Rejected", "pending-player-design":"Pending design decision",
  "requires-correction":"Requires correction", "requires-regeneration":"Requires regeneration", corrected:"Corrected and approved",
};
let rows = [];

function node(tag, content, parent) {
  const element = document.createElement(tag);
  if (content !== undefined) element.textContent = content;
  parent.append(element);
  return element;
}

function render() {
  const q = controls.query.value.trim().toLowerCase();
  const visible = rows.filter(row => row.name.toLowerCase().includes(q) &&
    ["collection", "species", "priority", "status"].every(key =>
      !controls[key].value || String(row[key]) === controls[key].value));
  gallery.replaceChildren();
  count.textContent = `${visible.length} artwork entries`;
  for (const row of visible) {
    const card = node("article", undefined, gallery);
    card.className = "review-card";
    node("h2", row.name, card);
    node("p", [row.species, collectionNames[row.collection], statusNames[row.status], row.form].filter(Boolean).join(" · "), card);
    if (row.artId) {
      const link = node("a", undefined, card);
      link.href = `/people-art/${encodeURIComponent(row.artId)}${row.pending ? "?review=1" : ""}`;
      Object.assign(node("img", undefined, link), {src:link.href, alt:`${row.name}, ${row.form}`, loading:"lazy", decoding:"async"});
    }
    if (row.notes) node("p", row.notes, card);
    if (row.pending || row.corrected || row.status === "duplicate") {
      for (const existing of row.existing) {
        const prior = node("a", "Approved comparison", card);
        prior.href = `/people-art/${encodeURIComponent(existing.id)}`;
      }
    }
  }
}

try {
  const response = await fetch("/api/people?review=1");
  if (!response.ok) throw new Error("Artwork gallery unavailable");
  const catalog = await response.json();
  rows = catalog.people.flatMap(person => person.artwork.map(art => ({
    name:person.name, artId:art.id, species:person.species || person.kind, collection:art.collection || "",
    priority:art.priority || "", pending:art.approval === candidate, corrected:art.corrected,
    status:art.corrected ? "corrected" : art.approval === candidate ? art.disposition || candidate : art.approval,
    notes:art.notes, form:art.form,
    existing:person.artwork.filter(item => item.id !== art.id && item.approval === "approved-reference"),
  })));
  for (const review of catalog.closed_artwork_reviews || []) {
    const person = catalog.people.find(item => item.name === review.name);
    rows.push({...review, existing:person?.artwork.filter(item => item.approval === "approved-reference") || []});
  }
  rows.sort((a,b) => (a.priority || 99) - (b.priority || 99) || a.name.localeCompare(b.name));
  for (const [key, element] of Object.entries(controls)) {
    if (key !== "query") {
      node("option", "All", element).value = "";
      const labels = key === "collection" ? collectionNames : key === "status" ? statusNames : {};
      for (const value of [...new Set(rows.map(row => row[key]).filter(Boolean))].sort()) {
        node("option", labels[value] || value, element).value = value;
      }
    }
    element.addEventListener("input", render);
  }
  const character = new URLSearchParams(location.search).get("character");
  if (character && !controls.query.value) controls.query.value = character;
  render();
} catch (error) {
  count.textContent = error.message;
}
