const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const auth = token ? {Authorization: "Bearer " + token} : {};
const content = $("content");
let home, sequence = 0, lastPage = 0;
const names = {player:"Player character", skills:"Skills & mastery", quests:"Quest journal",
  continuity:"Continuity questions", documentation:"System documentation", rules:"Campaign rules",
  travel:"Travel", operations:"Independent operations", proposals:"Proposals · inactive"};
const label = k => names[k] || k.replaceAll("_", " ").replaceAll("-", " ").replace(/^./, s => s.toUpperCase());
function el(tag, parent, text, style) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (style) node.className = style;
  parent.append(node);
  return node;
}
function action(parent, text, fn, style) {
  const button = el("button", parent, text, style);
  button.type = "button";
  button.onclick = fn;
  return button;
}
function picture(parent, row, width) {
  const img = el("img", parent);
  img.alt = "Portrait of " + row.title;
  img.loading = "lazy";
  img.width = width;
  img.onerror = () => img.replaceWith(document.createTextNode("Artwork unavailable"));
  img.src = "/people-art/" + encodeURIComponent(row.art);
}
function show(parent, value) {
  if (value == null || value === "" || (typeof value === "object" && !Object.keys(value).length)) {
    el("small",parent,"No verified entry");
  } else if (typeof value !== "object") {
    el("pre",parent,String(value));
  } else if (Array.isArray(value)) {
    const list = el("ul",parent);
    for (const v of value) show(el("li",list),v);
  } else {
    const dl = el("dl",parent);
    for (const [k,v] of Object.entries(value)) {
      el("dt",dl,label(k));
      show(el("dd",dl),v);
    }
  }
}
function disclosure(parent, title, value) {
  const d = el("details",parent,null,"record");
  el("summary",d,title);
  d.addEventListener("toggle", () => {
    if (d.open && d.childElementCount === 1) show(el("div",d),value);
  });
}
async function load(params, callback) {
  const id = ++sequence;
  $("notice").textContent = "Retrieving records…";
  content.replaceChildren();
  try {
    const response = await fetch("/api/campaign?" + new URLSearchParams(params), {headers:auth,cache:"no-store"});
    if (!response.ok) throw Error();
    const data = await response.json();
    if (id !== sequence) return;
    $("notice").textContent = (home || data).gm ? "Private · GM reference" : "Player directory · reviewed records";
    callback(data);
    $("page").focus({preventScroll:true});
    if (params.action !== "home") $("page").scrollIntoView({block:"start"});
  } catch {
    if (id !== sequence) return;
    $("notice").textContent = "Unable to open this view. Check your access or restart the local viewer.";
    action(content,"Retry",()=>load(params,callback));
  }
}
function browse(section) {
  $("search").reset();
  $("section").value = section;
  search();
}
const number = new Intl.NumberFormat("en-US");
const format = value => value == null ? "Unknown" : number.format(value);

function sectionDisclosure(parent, key, title, checkpoint, endpoint = "panel") {
  const panel = el("details", parent, null, "record campaign-section");
  panel.dataset.panel = key;
  el("summary", panel, title);
  const body = el("div", panel);
  body.setAttribute("aria-live", "polite");
  let status = "idle";
  panel.addEventListener("toggle", async () => {
    if (!panel.open || status !== "idle") return;
    status = "loading";
    body.replaceChildren();
    el("small", body, "Loading section…");
    try {
      const query = new URLSearchParams({action:endpoint, section:key, checkpoint});
      const response = await fetch("/api/campaign?" + query, {headers:auth, cache:"no-store"});
      if (!response.ok) throw Error();
      const result = await response.json();
      body.replaceChildren();
      show(body, result.value);
      status = "loaded";
    } catch {
      body.replaceChildren();
      el("small", body, "Section unavailable. Refresh the dashboard to check the checkpoint.");
      status = "idle";
    }
  });
}

function culinaryWorkspace(parent, checkpoint) {
  const details = el("details", parent, null, "record");
  details.dataset.culinaryWorkspace = "";
  el("summary", details, "Culinary");
  const body = el("div", details);
  let loaded = false;
  details.addEventListener("toggle", async () => {
    if (!details.open || loaded) return;
    loaded = true;
    try {
      const response = await fetch("/api/campaign?action=culinary-index", {headers:auth, cache:"no-store"});
      if (!response.ok) throw Error();
      const data = await response.json();
      const panels = el("div", body, null, "campaign-sections");
      for (const [key, title] of Object.entries(data.panels)) {
        sectionDisclosure(panels, key, title, checkpoint, "culinary-panel");
      }
      const form = el("form", body);
      const inputLabel = el("label", form, "Exact recipe ID ");
      const recipe = el("input", inputLabel);
      recipe.required = true;
      const submit = el("button", form, "Open recipe card");
      submit.type = "submit";
      const output = el("div", body);
      output.setAttribute("aria-live", "polite");
      form.addEventListener("submit", async event => {
        event.preventDefault();
        output.textContent = "Looking up recipe…";
        try {
          const query = new URLSearchParams({action:"culinary-panel", section:"recipe-catalog",
                                             subject:recipe.value.trim(), checkpoint});
          const found = await fetch("/api/campaign?" + query, {headers:auth, cache:"no-store"});
          if (!found.ok) throw Error();
          const card = await found.json();
          output.replaceChildren();
          if (card.value.cards?.length) show(output, card.value.cards[0]);
          else el("p", output, "Recipe unavailable for this query.");
        } catch {
          output.textContent = "Recipe unavailable. Refresh the dashboard to check the checkpoint.";
        }
      });
      const actions = el("div", body, null, "choice-list");
      for (const [id, title] of Object.entries(data.actions)) {
        action(actions, title, () => {
          const draft = $("action-draft");
          if (!draft) return;
          const amount = id === "change-servings" ? " Requested servings: " : "";
          draft.value = title + (recipe.value.trim() ? " · " + recipe.value.trim() : "") + "." + amount;
          draft.focus();
        });
      }
    } catch {
      outputCulinaryError(body);
      loaded = false;
    }
  });
}

function outputCulinaryError(body) {
  body.replaceChildren();
  el("p", body, "Culinary workspace unavailable. Reopen to retry.");
}

function draftChoices(parent, choices) {
  if (!choices.length) return;
  const area = el("section", parent, null, "action-draft");
  el("h2", area, "Draft an action");
  const buttons = el("div", area, null, "choice-list");
  const draft = el("textarea", area);
  draft.id = "action-draft";
  draft.setAttribute("aria-label", "Draft action");
  draft.placeholder = "Enter an action in your own words";
  for (const choice of choices) {
    action(buttons, choice.letter + ". " + choice.label, () => {
      draft.value = choice.id === "custom" ? "" : choice.label + ". ";
      draft.focus();
    });
  }
  action(area, "Copy action", async () => {
    if (!draft.value.trim()) {
      draft.focus();
      return;
    }
    draft.select();
    try { await navigator.clipboard.writeText(draft.value); $("notice").textContent = "Action copied"; }
    catch { $("notice").textContent = "Action selected. Use your keyboard to copy."; }
  });
}

function dashboard() {
  load({action:"home"}, data => {
    if (!home) {
      for (const key of data.sections) {
        $("section").add(new Option(label(key),key));
        const button = action($("shelves"),label(key),()=>browse(key));
        button.dataset.section = key;
      }
      for (const key of data.facets) $("field").add(new Option(label(key),key));
    }
    home = data;
    $("search").reset();
    const s = data.summary;
    const hero = el("div",content,null,"hero");
    if (data.gm) {
      const c = s.scene, p = s.character, environment = s.environment;
      const calendar = s.calendar;
      const date = calendar ? `${calendar.date_label} · ${calendar.weekday}` : c.date;
      const timing = calendar ? `Annual Day ${calendar.annual_day} · ${calendar.time_label}` : c.time;
      el("div",hero,[date,timing,c.status].join(" · "),"kicker");
      el("h1",hero,c.location);
      el("p",hero,s.persona + " · Level " + format(p.level) + " · Public Rank " + (p.public_rank ?? "Unverified"),"identity");
      const grid = el("dl",hero,null,"stats");
      for (const [title,value] of [["HP",format(p.hp)+" / "+format(p.hp_max)],
          ["MP",format(p.mp)+" / "+format(p.mp_max)],["DEF",format(p.equipped_defense)]]) {
        const box = el("div",grid);
        el("dt",box,title);
        el("dd",box,value);
      }
      const regional = environment.meteorological_season?.name;
      const seasonLabel = regional ? "Local season" : "Reference season";
      const season = regional || environment.reference_season || "Unknown";
      const temperature = environment.temperature_c == null ? "Unknown" : format(environment.temperature_c) + " °C";
      el("p",hero,`${seasonLabel} · ${label(season)} | Weather · ${label(environment.current_conditions || environment.weather_status)} | Temperature · ${temperature}`,"environment-line");
      for (const warning of environment.environmental_warnings || []) el("p",hero,label(warning),"warning");
      for (const item of s.equipment || []) {
        if (item.status && item.reference_id) el("small",hero,label(item.reference_id) + " · " + (item.qualification || label(item.status)),"gear-line");
      }
      el("p",hero,c.situation);
      action(content,"Open GPT handoff",handoff,"primary");
      const list = el("div",content,null,"campaign-sections");
      for (const [key,title] of Object.entries(s.sections)) sectionDisclosure(list,key,title,s.checkpoint_id);
      culinaryWorkspace(content, s.checkpoint_id);
      draftChoices(content,s.choices);
    } else {
      el("div",hero,"Living world · Field journal","kicker");
      el("h1",hero,"People of Vellorin");
      el("p",hero,"Search by name or browse the journal.");
    }
    el("h2",content,"Crossroads Company");
    const cards = el("div",content,null,"portraits");
    for (const r of data.featured) {
      const item = action(cards,null,()=>record(r.id,true));
      picture(item,r,150);
      el("span", item,r.title);
    }
  });
}
function handoff() {
  load({action:"handoff"},data=>{
    el("h1",content,"Session handoff");
    const text=el("textarea",content);
    text.setAttribute("aria-label","Copyable GM handoff");
    text.readOnly=true;
    text.value=data.text;
    action(content,"Copy handoff",async()=>{
      text.select();
      try { await navigator.clipboard.writeText(text.value); $("notice").textContent="Copied private handoff"; }
      catch { $("notice").textContent="Text selected. Use your keyboard to copy."; }
    });
  });
}
function record(id, featured=false) {
  load({action:"record",id},r=>{
    action(content,featured?"Back to dashboard":"Back to results",featured?dashboard:()=>search(lastPage));
    el("h1",content,r.title);
    el("p",content,r.status+" · "+r.id);
    el("small",content,r.owner);
    if (r.art) picture(content,r,240);
    else el("p",content,"No approved portrait available.");
    if (typeof r.content === "string") {
      const parts=r.content.replace(/^---\n[\s\S]*?\n---\n/,"").split(/\n(?=#{1,4} )/);
      for (const part of parts.filter(x=>x.trim())) {
        const [title,...body]=part.trim().split("\n");
        if (!body.length && title.startsWith("#")) continue;
        disclosure(content,title.startsWith("#")?title.replace(/^#+ /,""):"Record",
                   title.startsWith("#")?body.join("\n"):part);
      }
    } else {
      for (const [key,value] of Object.entries(r.content)) disclosure(content,label(key),value);
    }
    disclosure(content,"Reference & scope",{owner:r.owner,visibility:r.visibility,aliases:r.aliases,limits:r.missing});
  });
}
function search(offset=0) {
  lastPage=offset;
  const section=$("section").value;
  const params={action:"search",section,q:$("query").value,offset};
  if ($("value").value) params[$("field").value]=$("value").value;
  for (const button of $("shelves").children) button.setAttribute("aria-current",String(button.dataset.section===section));
  load(params,data=>{
    el("h1",content,section?label(section):"All records");
    el("p",content,data.total?data.total+" records · "+(offset+1)+"–"+(offset+data.results.length):"No matching records. Try a different spelling or clear the filters.","kicker");
    for (const row of data.results) {
      const button=action(content,null,()=>record(row.id),"result");
      if (row.art) picture(button,row,54);
      const title=el("span",button,row.title);
      el("small",title,row.id+" · "+row.status);
    }
    const pager=el("div",content,null,"line");
    if(offset) action(pager,"Previous",()=>search(offset-18));
    if(offset+data.results.length<data.total) action(pager,"Next",()=>search(offset+18));
  });
}
$("search").onsubmit=e=>{ e.preventDefault(); search(); };
$("home").onclick=dashboard;
$("section").onchange=()=>search();
dashboard();
