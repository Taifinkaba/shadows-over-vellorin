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
      const c = s.checkpoint, b = s.wandering, p = s.stats;
      const calendar = s.calendar;
      const date = calendar ? `${calendar.date_label} · ${calendar.weekday}` : c.date;
      const timing = calendar ? `Annual Day ${calendar.annual_day} · ${calendar.time_label}` : c.time;
      el("div",hero,[date,timing,c.status].join("  ·  "),"kicker");
      el("h1",hero,c.location);
      el("p",hero,s.persona + " · " + (b.next_chapter ?? "Awaiting Session 5"));
      el("p",hero,s.situation);
      const grid = el("div",content,null,"grid");
      for (const [title,value] of [["Health",p.hp+" / "+p.hp_max],["Personal mana",p.mp+" / "+p.mp_max],
          ["Level",p.level],["Public rank",s.persona === "Duskiel" ? b.public_rank : b.venom_public_rank ?? "Unverified"]]) {
        const box = el("div",grid,null,"panel");
        el("small",box,title);
        el("strong",box,value);
      }
      action(content,"Open GPT handoff",handoff,"primary");
      disclosure(content,"Objectives & commitments",[...s.objectives,b.next_meeting,s.verification]);
      disclosure(content,"Party & independent assignments",{party:s.party, present:s.companions,
        contract:b.active_contract,legion_total:b.legion_total,assignment_owner:"entities/mechanics/shadow-legion.md"});
      disclosure(content,"Equipment & permissions",{equipment:s.equipment,policy:s.permissions});
      disclosure(content,"Personal balances",{earned_cp:b.earned_purse_cp,reserve_cp:b.emergency_reserve_cp});
      if (s.session4) {
        disclosure(content,"The Ashen Mile",s.session4.contract);
        disclosure(content,"Returning caravan",{horses:s.session4.horses,vehicles:s.session4.vehicles});
        disclosure(content,"Progression",{summary:s.verification,...s.session4.close});
        disclosure(content,"Open evidence",s.session4.verification);
      }
      if (s.session3) for (const key of ["contract","appointment","construction","salvage","companions","transport","atlas","research","pending"]) disclosure(content,key,s.session3[key]);
      disclosure(content,"World settings",s.settings);
    } else {
      el("div",hero,"Living world  ·  Field journal","kicker");
      el("h1",hero,"People of Vellorin");
      el("p",hero,"Explore known faces, affiliations and companions. Search by name or choose a directory.");
    }
    el("h2",content,"Crossroads Company");
    const cards = el("div",content,null,"portraits");
    for (const r of data.featured) {
      const item = action(cards,null,()=>record(r.id,true));
      picture(item,r,150);
      el("span", item,r.title);
    }
    el("h2",content,"Browse the journal");
    const menu = el("div",content,null,"grid");
    for (const key of data.sections) action(menu,label(key),()=>browse(key));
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
