const $ = id => document.getElementById(id);
const detail = $("people-detail");
const list = $("people-results");
const filterFields = {
  species: "Species", sex: "Sex", rank: "Guild rank", level: "Level", profession: "Occupation",
  factions: "Faction or group", region: "Region", living_status: "Living status",
  relationship_categories: "Relationship category", completeness: "Completeness",
  artwork: "Artwork", verification: "Verification",
};
const filters = new Map();
let catalog;
let visible = [];
let selected;
const readable = key => key.replaceAll("_", " ").replace(/^./, letter => letter.toUpperCase());

function node(tag, value, parent) {
  const item = document.createElement(tag);
  if (value !== undefined) item.textContent = value;
  if (parent) parent.append(item);
  return item;
}

function values(person, key) {
  if (key === "artwork") return [person.artwork.length ? "Available" : "Unavailable"];
  const value = person[key];
  return (Array.isArray(value) ? value : [value]).filter(v => v != null).map(String);
}

function option(select, label, value) {
  node("option", label, select).value = value;
}

function options(field, label) {
  const container = $("people-filters");
  const id = `filter-${field}`;
  node("label", label, container).htmlFor = id;
  const select = node("select", undefined, container);
  select.id = id;
  option(select, "All", "");
  const set = new Set(catalog.people.flatMap(p => values(p, field)));
  for (const value of [...set].sort((a, b) => a.localeCompare(b, undefined, {numeric:true}))) option(select, value, value);
  select.addEventListener("change", refresh);
  filters.set(field, select);
}

function ageField(id,label) {
  const container = $("people-filters");
  node("label", label, container).htmlFor = id;
  const input = node("input", undefined, container);
  Object.assign(input,{id,type:"number",min:"0"});
  input.addEventListener("input", refresh);
}

function refresh() {
  const query = $("people-search").value.trim().toLowerCase();
  const group = $("people-view").value;
  const min = $("age-min").value;
  const max = $("age-max").value;
  visible = catalog.people.filter(p => {
    const haystack = [p.name,...p.aliases,p.profession,p.species,...p.factions,...p.locations].filter(Boolean).join(" ").toLowerCase();
    return query.split(/\s+/).every(term => haystack.includes(term))
      && (!group || p.factions.includes(group))
      && [...filters].every(([key, select]) => !select.value || values(p, key).includes(select.value))
      && (!min || p.age != null && p.age >= Number(min))
      && (!max || p.age != null && p.age <= Number(max));
  });
  list.replaceChildren();
  for (const p of visible) {
    const button = node("button", p.name, node("li", undefined, list));
    button.type = "button";
    button.dataset.id = p.id;
    if (p.id === selected) button.setAttribute("aria-current","true");
    button.addEventListener("click", () => selectPerson(p));
  }
  $("people-status").textContent = `${visible.length} matching characters`;
}

function valueText(value) {
  if (value == null) return "Unassessed";
  if (typeof value !== "object") return String(value);
  if (Array.isArray(value)) return value.map(valueText).join(", ");
  if ("unit" in value) return `${value.value} ${value.unit}`;
  if ("activation_cost" in value) return `${value.name}, ${value.activation_cost} ${value.resource}: ${value.effect || "Effect unassessed"}`;
  if ("evidence" in value && "value" in value) {
    const label = valueText(value.value);
    const qualifiers = [value.evidence.replaceAll("-", " "), value.scope === "historical" ? "historical reading" : null,
                        value.scope === "design-reference" ? "reference design" : null].filter(Boolean);
    return value.value === null ? label : `${label} · ${qualifiers.join(" · ")}`;
  }
  return Object.entries(value).map(([key, item]) => `${readable(key)}: ${valueText(item)}`).join("; ");
}

function disclosure(title, data) {
  const section = node("details", undefined, detail);
  node("summary", title, section);
  if (Array.isArray(data)) {
    const ul = node("ul", undefined, section);
    data.forEach(item => node("li", valueText(item), ul));
  } else {
    const dl = node("dl", undefined, section);
    for (const [key, value] of Object.entries(data)) {
      node("dt", readable(key), dl);
      node("dd", valueText(value), dl);
    }
  }
}

function showPools(combat) {
  for (const [key,label] of [["hp","HP"],["mp","MP"]]) {
    const amount = combat[key]?.value, max = combat[`${key}_max`]?.value;
    if (Number.isFinite(amount) && Number.isFinite(max) && max > 0) {
      const row = node("div",undefined,detail);row.className="resource";
      node("span",label,row);
      Object.assign(node("meter",undefined,row),{max,value:amount});
      node("span",`${amount} / ${max}`,row);
    }
  }
}

function selectPerson(p, focus = true) {
  selected = p.id;
  detail.replaceChildren();
  node("h2", p.name, detail);
  node("p", [p.species,p.profession].filter(Boolean).join(" · ") || "Reference profile", detail);
  for (const artwork of p.artwork) {
    const link = node("a",undefined,detail);
    link.href = `/people-art/${encodeURIComponent(artwork.id)}`;
    const image = node("img",undefined,link);
    Object.assign(image,{src:link.href,alt:`${p.name} · ${artwork.form}`,className:"portrait",loading:"lazy"});
    node("small", [readable(artwork.approval.replaceAll("-", "_")),artwork.era,artwork.notes].filter(Boolean).join(" · "),detail);
  }
  showPools(p.sections.combat);
  disclosure("Identity", {species:p.species,sex:p.sex,reference_age:p.age,profession:p.profession,
                          affiliations:p.factions, reported_locations:p.locations, living_status:p.living_status, guild_rank:p.rank, level:p.level});
  for (const name of ["identity_reference","appearance","appearance_reference","visual_attire","social","combat","combat_assessment","historical_combat","skills","historical_skills","magic","equipment","economics","relationships","history","species_details"]) {
    const section=p.sections[name] ?? {};
    if (Object.keys(section).length) disclosure(readable(name),section);
  }
  const links = catalog.connections.filter(edge => edge.source === p.id || edge.target === p.id);
  if (links.length) disclosure("Known connections",links.map(edge => {
    const other = catalog.people.find(person => person.id === (edge.source === p.id ? edge.target : edge.source));
    return `${other.name} · ${edge.label}`;
  }));
  const review = node("a", "Review artwork candidates", detail);
  review.href = `/artwork-review?character=${encodeURIComponent(p.name)}`;
  disclosure("Source references",p.source_refs);
  for (const button of list.querySelectorAll("button")) {
    if (button.dataset.id === selected) button.setAttribute("aria-current","true");
    else button.removeAttribute("aria-current");
  }
  if (focus) detail.focus({preventScroll:true});
}

function heightView() {
  detail.replaceChildren();
  node("h2","Height comparison",detail);
  node("p","Uses reviewed measurements for the current selection of characters.",detail);
  const rows = visible.flatMap(p => {
    const measurement = p.sections.appearance.height?.value;
    if (!measurement) return [];
    const inches = measurement.value * ({in:1,ft:12,cm:1/2.54,m:100/2.54}[measurement.unit]);
    return Number.isFinite(inches) ? [{name:p.name,inches}] : [];
  }).sort((a,b)=>a.inches-b.inches);
  const maximum = Math.max(1,...rows.map(p=>p.inches));
  if (!rows.length) node("p","No reviewed heights match the current filters.",detail);
  for (const p of rows) {
    const row=node("p",undefined,detail);row.className="comparison";
    node("label",p.name,row);
    node("span",undefined,row).style.width=`${100*p.inches/maximum}%`;
    node("strong",`${p.inches.toFixed(0)} in`,row);
  }
}

function relationshipView() {
  detail.replaceChildren();
  node("h2",$("people-view").value==="ashvale-family"?"Ashvale family connections":"Relationship graph",detail);
  const ids = new Set(visible.map(p=>p.id));
  const edges=catalog.connections.filter(e=>ids.has(e.source)&&ids.has(e.target));
  const people = [...new Set(edges.flatMap(e=>[e.source,e.target]))].map(id=>catalog.people.find(p=>p.id===id));
  if (!people.length) return node("p","No reviewed connections match the current view.",detail);
  const canvas=node("canvas",undefined,detail);canvas.width=740;canvas.height=415;
  canvas.setAttribute("aria-label","Reviewed connections, listed below");
  const ctx=canvas.getContext("2d");
  const coords=new Map(people.map((p,i)=>[p.id,[370+250*Math.cos(i*2*Math.PI/people.length),206+140*Math.sin(i*2*Math.PI/people.length)]]));
  ctx.strokeStyle="#9a7a63";ctx.lineWidth=2;
  for(const e of edges){const a=coords.get(e.source),b=coords.get(e.target);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();}
  ctx.fillStyle="#3a2924";ctx.font="15px Georgia";ctx.textAlign="center";
  for(const p of people){const [x,y]=coords.get(p.id);ctx.beginPath();ctx.arc(x,y,6,0,2*Math.PI);ctx.fill();ctx.fillText(p.name,x,y-13);}
  const ul=node("ul",undefined,detail);
  const names=new Map(people.map(p=>[p.id,p.name]));
  for(const e of edges) node("li",`${names.get(e.source)} · ${e.label} · ${names.get(e.target)}`,ul);
}

function coverageView() {
  detail.replaceChildren();
  node("h2","Character coverage",detail);
  disclosure("Current view", {profiles:visible.length,with_application_details:visible.filter(p=>p.completeness==="detailed").length,
    with_artwork:visible.filter(p=>p.artwork.length).length,partial_records:visible.filter(p=>p.completeness==="partial").length}).open=true;
}

async function start() {
  const response=await fetch("/api/people");
  if (!response.ok) throw new Error("Directory unavailable");
  catalog=await response.json();
  option($("people-view"),"All reviewed characters","");
  for (const key of catalog.views) option($("people-view"),key.replaceAll("-"," "),key);
  for (const [key,label] of Object.entries(filterFields)) options(key,label);
  ageField("age-min","Minimum reference age");ageField("age-max","Maximum reference age");
  $("people-search").addEventListener("input",refresh);
  $("people-view").addEventListener("change",refresh);
  $("height-view").addEventListener("click",heightView);
  $("relationship-view").addEventListener("click",relationshipView);
  $("coverage-view").addEventListener("click",coverageView);
  refresh();
}
start().catch(()=>{$("people-status").textContent="The character directory could not load.";});
