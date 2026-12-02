const $ = id => document.getElementById(id);
const spec = await (await fetch("/cartography.json")).json();
const state = {data:null, id:"vellorin", highlight:null, selected:null, route:null};
const map = L.map("map", {crs:L.CRS.Simple, minZoom:-5, maxZoom:4, zoomSnap:.25}).setView([0,0],0);
const controls = [
  ["terrain","Terrain"],["borders","Borders"],["settlement","Settlements"],["property","Properties"],
  ["road","Roads"],["trail","Trails"],["water","Rivers & lakes"],["gateway","Gateways"],["celestial","Celestial"],
  ["historical","Historical"],["owned","Owned parcel"],["expansion","Proposed expansion"],["engineering","Engineering groups"],["proposed","Proposals"],["discovery","Discovery"],["grid","Grid"],
];
const filters = {};
for (const [id,label] of controls) {
  const input = document.createElement("input");
  input.type = "checkbox";
  input.checked = id !== "grid";
  input.id = `layer-${id}`;
  input.addEventListener("change", () => draw(false));
  const wrapper = document.createElement("label");
  wrapper.append(input, label);
  $("layers").append(wrapper);
  filters[id] = input;
}

const element = (tag,text) => Object.assign(document.createElement(tag),{textContent:text});
const option = (value,label) => Object.assign(element("option",label),{value});
const button = (text,click) => {
  const node=element("button",text);
  node.type="button";
  node.addEventListener("click",click);
  return node;
};
const layers=L.layerGroup().addTo(map);
const labels=L.layerGroup().addTo(map);
const scaleControl=L.control({position:"bottomleft"});
scaleControl.onAdd=()=>{
  const body=element("div","");
  body.className="atlas-scale";
  return body;
};
scaleControl.addTo(map);
for (const [i,id] of spec.layers.entries()) {
  const pane=map.createPane(`atlas-${id}`);
  pane.style.zIndex=String(310+i*10);
}
const paneFor=id=>`atlas-${id}`;
const enabled = id => filters[id].checked;
const isHistoric = () => $("edition").value === "historical";
const catalog = () => state.data.features;
const frame = () => state.data.maps[state.id];
const height = meta => meta.bounds[meta.projection === "xz" ? 2 : 1];
export const toLeaflet = (xy, h, vertical=false) => [vertical ? xy[2] : h-xy[1], xy[0]];
const point = xy => toLeaflet(xy,height(frame()),frame().projection==="xz");

async function api(path, args={}) {
  const edition={v1:"year860-worldforge-v1",v2:"year860-worldforge-v2",current:"year860-worldforge-v2.1"}[$("edition").value]
    || "year860-worldforge-v2.1";
  const parameters=new URLSearchParams({...args,edition,draft:$("draft").checked?"1":"0"});
  const response=await fetch(`/api/${path}?${parameters}`);
  const data=await response.json();
  if(!response.ok) throw new Error(data.error);
  return data;
}
const themeId=()=> $("theme").value || state.data.defaultThemes[state.id];
const theme=()=>spec.themes[themeId()];
$("theme").replaceChildren(option("","Automatic"),...Object.entries(spec.themes).map(([id,row])=>option(id,row.name)));

const categoryLayer={city:"settlement",capital:"settlement",land:"terrain",elevation:"terrain",forest:"terrain",
  territory:"borders",administrative:"borders",river:"water",realm:"gateway",arcane:"terrain",unresolved:"discovery"};
const showFeature=p=>{
  const filter=categoryLayer[p.category]||p.category;
  return matchesDiscovery(p) && (enabled("proposed") || p.placementStatus!=="proposed")
    && (enabled("historical") || p.atlasStatus!=="historical")
    && (!filters[filter] || enabled(filter)) && (!p.engineeringGroup || enabled("engineering"));
};
let labelRequest=0, labelFrame=0;
function updateScale(){
  const control=scaleControl.getContainer();
  const scale=state.data && !isHistoric() && frame().scale;
  control.replaceChildren();
  control.hidden=!scale;
  if(!scale)return;
  const origin=map.containerPointToLatLng([0,0]);
  const sample=map.containerPointToLatLng([88,0]);
  const maxMeters=Math.abs(sample.lng-origin.lng)*scale.metersPerUnit;
  const magnitude=10**Math.floor(Math.log10(maxMeters));
  const meters=Math.floor(maxMeters/magnitude)*magnitude;
  const text=element("span",meters>=1000?`${meters/1000} km`:`${Number(meters.toPrecision(3))} m`);
  text.style.minWidth=`${88*meters/maxMeters}px`;
  control.append(text);
}
function scheduleLabels(){
  updateScale();
  $("map").dataset.labelMap="";
  const request=++labelRequest;
  cancelAnimationFrame(labelFrame);
  labelFrame=requestAnimationFrame(()=>drawLabels(request).catch(showError));
}
async function drawLabels(request){
  labels.clearLayers();
  if(!state.data || isHistoric() || $("edition").value!=="current")return;
  const northwest=map.containerPointToLatLng([0,0]), southeast=map.containerPointToLatLng(map.getSize());
  const width=map.getSize().x;
  if(width<100 || width>4000)return;
  const crop=[northwest.lng,height(frame())-northwest.lat,southeast.lng-northwest.lng,northwest.lat-southeast.lat];
  const eligible=Object.values(catalog()).filter(f=>f.properties.mapId===state.id && showFeature(f.properties));
  if(!eligible.length){ $("map").dataset.labelMap=state.id; return; }
  const layout=await api("scene",{map:state.id,theme:themeId(),width,bounds:crop.join(","),
    selected:state.selected || "",labels:eligible.map(f=>f.id).join(",")});
  if(request!==labelRequest || isHistoric())return;
  for(const row of layout.labels){
    const f=catalog()[row.id];
    if(!f || !showFeature(f.properties))continue;
    const body=element("span",row.lines.join("\n"));
    body.className="atlas-map-label";
    body.dataset.feature=row.id;
    body.style.color=theme().ink;
    body.style.setProperty("--halo",theme().paper);
    body.style.fontFamily=spec.typography.serif;
    body.style.fontSize=`${row.size}px`;
    body.style.fontWeight=row.priority>=76?"700":"500";
    body.style.transform=`rotate(${row.angle}deg)`;
    body.style.transformOrigin=`0 ${row.size}px`;
    const at=map.containerPointToLatLng([row.x,row.y-row.size]);
    L.marker(at,{pane:paneFor("labels"),interactive:false,keyboard:false,
      icon:L.divIcon({className:"atlas-label-icon",html:body,iconSize:[0,0],iconAnchor:[0,0]})}).addTo(labels);
    if(row.leader)L.polyline([map.containerPointToLatLng(row.anchor),at],{
      pane:paneFor("labels"),interactive:false,color:theme().ink,weight:1,opacity:.55}).addTo(labels);
  }
  $("map").dataset.labelMap=state.id;
}
map.on("moveend",scheduleLabels);
map.on("zoomend",()=>draw(false));

function symbolIcon(id,p,isCurrent,fill,ink){
  const name=isCurrent?"checkpoint":p.engineeringGroup?"engineering":spec.symbolByFeature[id] || (p.category in spec.symbols?p.category:"site");
  const span=document.createElement("span");
  const detail=state.id!=="vellorin" || map.getBounds().getEast()-map.getBounds().getWest()<frame().bounds[0]*spec.zoom.worldFrameFraction;
  const ornament=detail && ["capital","city","settlement","property"].includes(name)
    ? `<path d="M-3 3 H3 M0 -2 V3" stroke="${theme().paper}" stroke-width="1"/>`:"";
  span.innerHTML=`<svg viewBox="-9 -9 18 18" width="18" height="18" aria-hidden="true"><path d="${spec.symbols[name]}" fill="${fill}" stroke="${ink}" stroke-width="1"/>${ornament}</svg>`;
  return L.divIcon({className:"atlas-symbol",html:span,iconSize:[18,18],iconAnchor:[9,9]});
}

function mapOptions() {
  if(isHistoric()){
    $("map-select").replaceChildren(...["i","ii","iii","iv"].map((id,i)=>option(id,`Sheet ${i+1}`)));
  } else {
    $("map-select").replaceChildren(...Object.values(state.data.maps).map(row=>option(row.id,row.name)));
    $("map-select").value=state.id;
  }
}
let refreshRevision=0;
async function refresh(){
  const request=++refreshRevision;
  const data=await api("atlas");
  if(request!==refreshRevision || isHistoric()) return;
  state.data=data;
  const group=$("group").value;
  const mode=$("mode").value;
  if(!state.data.maps[state.id])state.id="vellorin";
  const cp=state.data.checkpoint;
  $("checkpoint").textContent=cp ? `${cp.location} · ${cp.date}, ${cp.time} · ${cp.status}` : "Closing marker unavailable in this export";
  $("location-options").replaceChildren(...Object.values(catalog()).map(row=>option(row.id,row.properties.name)));
  $("mode").replaceChildren(...Object.keys(state.data.profiles).map(id=>option(id,id.replaceAll("-"," "))));
  $("group").replaceChildren(...state.data.groups.map(id=>option(id,
    `${id} · ${state.data.approvedGroups.includes(id)?"approved":"pending"}`)));
  if(state.data.groups.includes(group))$("group").value=group;
  showGroupStatus();
  if(mode in state.data.profiles)$("mode").value=mode;
  mapOptions();
  search();
  draw(true);
}
function selectMap(id){
  if(!state.data.maps[id]) return;
  state.id=id;
  if(isHistoric())$("edition").value="current";
  mapOptions();
  draw(true);
}
function draw(fit){
  if(!state.data)return;
  $("historical").hidden=!isHistoric();
  $("map").hidden=isHistoric();
  if(isHistoric()){
    labels.clearLayers();
    $("map").dataset.labelMap="";
    updateScale();
    $("historical").src=`/history/${$("map-select").value}.png`;
    $("breadcrumb").textContent="Archived illustrated edition";
    $("annotations").hidden=true;
    $("notice").textContent="Year 860 conceptual illustration retained as a historical presentation edition.";
    return;
  }
  const meta=frame(), h=height(meta);
  const annotations=state.data.annotations.filter(row=>row.mapId===state.id);
  $("annotations").hidden=!annotations.length;
  $("annotations").replaceChildren(...annotations.flatMap(row=>{
    const anchor=element("a",row.name);
    anchor.href=`https://github.com/Taifinkaba/shadows-over-vellorin/blob/main/${row.sources[0]}`;
    anchor.rel="noopener noreferrer";
    anchor.target="_blank";
    return [anchor,element("span",row.note ? ` — ${row.note} ` : " · ")];
  }));
  $("notice").textContent=[$("draft").checked?"Draft geometry preview":"Approved and historical data",
    meta.scale ? `${meta.scale.metersPerUnit} m per unit · ${meta.scale.status}` : "No calibrated physical scale",
    meta.coordinateSystem==="schematic"?"Schematic relationships":null,
    meta.completenessStatus ? `${meta.completenessStatus} map` : null,meta.relationshipType,meta.geographyApprovalStatus,
    meta.parentAttachmentStatus ? `Attachment ${meta.parentAttachmentStatus}` : null,
    `${state.data.proposalId} · ${state.data.revision.slice(0,12)}`].filter(Boolean).join(" · ");
  if(meta.coverageDescription)$("notice").textContent+=` · ${meta.coverageDescription}`;
  const chain=[];
  for(let row=meta; row; row=state.data.maps[row.parent]) chain.unshift(button(row.name,()=>selectMap(row.id)));
  $("breadcrumb").replaceChildren(...chain);
  layers.clearLayers();
  const bounds=[[0,0],[h,meta.bounds[0]]];
  $("map").style.background=theme().water;
  L.rectangle(bounds,{pane:paneFor("water"),color:theme().ink,weight:1,fillColor:theme().water,fillOpacity:1,interactive:false}).addTo(layers);
  if(enabled("grid")) for(let n=1;n<10;n++){
    L.polyline([[0,meta.bounds[0]*n/10],[h,meta.bounds[0]*n/10]],{color:"#615b49",weight:1,interactive:false}).addTo(layers);
    L.polyline([[h*n/10,0],[h*n/10,meta.bounds[0]]],{color:"#615b49",weight:1,interactive:false}).addTo(layers);
  }
  const terrain=spec.terrain;
  const color={land:theme().paper,water:terrain.shallows,river:terrain.river,forest:terrain.forest,
    terrain:terrain.grassland,elevation:terrain.mountain,mountain:terrain.mountain,trail:terrain.road,
    ...spec.colors};
  for(const f of Object.values(catalog())){
    const p=f.properties;
    if(!f.geometry || p.mapId!==state.id || !showFeature(p))continue;
    const politics=["territory","administrative"].includes(p.category);
    const kingdom=f.id==="tiravel-island"?"tiravel":f.id;
    const terrainOverride=spec.terrainByFeature[f.id];
    const fill=terrain[terrainOverride] || spec.colors[p.engineeringGroup] || spec.kingdoms[kingdom]
      || color[p.category] || (politics?spec.kingdoms.unassigned:theme().ink);
    const isCurrent=state.data.checkpoint?.featureId===f.id;
    const stroke=state.highlight===p.proposalGroup?spec.colors.checkpoint:
      ["river","trail"].includes(p.category)?fill:theme().ink;
    const line=p.placementStatus==="proposed"?spec.lines.proposed:{weight:1.1};
    const options={color:stroke,weight:line.weight,fillColor:fill,fillOpacity:politics?theme().territoryOpacity:.86,
      dashArray:line.dash,pane:paneFor(politics?"politics":p.category==="land"?"land":p.category==="trail"?"transport":"terrain")};
    const drawGeometry=L.geoJSON(f,{...options,coordsToLatLng:point,style:()=>options,
      pointToLayer:(_,xy)=>L.marker(xy,{title:p.name,alt:p.name,pane:paneFor(isCurrent?"checkpoint":"symbols"),
        icon:symbolIcon(f.id,p,isCurrent,isCurrent?spec.colors.checkpoint:fill,theme().ink)})});
    const ring=f.geometry.type==="Polygon" && f.geometry.coordinates[0];
    const showArea=ring && meta.scale && ["owned","expansion"].includes(p.category);
    const doubledArea=showArea && ring.slice(1).reduce((sum,[x,y],i)=>sum+ring[i][0]*y-x*ring[i][1],0);
    const acres=showArea && Math.abs(doubledArea)*meta.scale.metersPerUnit**2/(2*4046.8564224);
    const title=showArea?`${p.name} · ${acres.toFixed(2)} acres`:p.name;
    drawGeometry.bindTooltip(element("span",isCurrent?`★ ${title}`:title));
    drawGeometry.on("click",()=>inspect(f.id,false));
    drawGeometry.addTo(layers);
    const texture=terrainOverride || p.category;
    if(spec.patterns[texture] && ["Polygon","MultiPolygon"].includes(f.geometry.type)){
      drawGeometry.eachLayer(feature=>{
        const path=feature.getElement();
        if(!path)return;
        const ns="http://www.w3.org/2000/svg";
        const paint=path.cloneNode();
        const pattern=document.createElementNS(ns,"pattern");
        const motif=document.createElementNS(ns,"path");
        pattern.id=`texture-${f.id}`;
        for(const [key,value] of Object.entries({width:28,height:24,patternUnits:"userSpaceOnUse"}))pattern.setAttribute(key,value);
        for(const [key,value] of Object.entries({d:spec.patterns[texture],fill:"none",stroke:theme().ink,opacity:.34}))motif.setAttribute(key,value);
        pattern.append(motif);
        // This ornament shares the approved polygon path and is removed with the feature.
        path.parentNode.append(pattern,paint);
        paint.setAttribute("fill",`url(#${pattern.id})`);
        paint.setAttribute("stroke","none");
        paint.setAttribute("opacity","1");
        paint.setAttribute("pointer-events","none");
        const sync=new MutationObserver(()=>paint.setAttribute("d",path.getAttribute("d")));
        sync.observe(path,{attributeFilter:["d"]});
        feature.on("remove",()=>{sync.disconnect();pattern.remove();paint.remove();});
      });
    }
    if(enabled("discovery") && p.discoveryStatus==="discovered" && f.geometry.type==="Point"){
      L.circleMarker(point(f.geometry.coordinates),{radius:13,color:"#597345",fill:false,weight:1,interactive:false}).addTo(layers);
    }
  }
  for(const r of Object.values(state.data.routes)){
    if(r.mapId!==state.id || !r.geometry || (!enabled("proposed")&&r.placementStatus==="proposed")
       || (!enabled("historical")&&r.status==="historical")
       || !enabled(r.routeType?.includes("trail")?"trail":"road"))continue;
    const line=spec.lines[r.status] || spec.lines.proposed;
    L.polyline(r.geometry.coordinates.map(point),{pane:paneFor("transport"),color:terrain.road,
      weight:line.weight*(theme().transportEmphasis?1.65:1),dashArray:line.dash})
      .bindTooltip(element("span",[`${r.origin} → ${r.destination} · ${r.status}`,
        ...(r.evidence?.durations || []).map(row=>row.qualifier)].join(" · "))).addTo(layers);
  }
  if(enabled("gateway"))for(const g of Object.values(state.data.gateways)){
    const a=catalog()[g.origin], b=catalog()[g.destination];
    if(a.properties.mapId===state.id && b.properties.mapId===state.id && a.geometry && b.geometry
       && (enabled("proposed") || [a,b].every(f=>f.properties.placementStatus!=="proposed"))){
      L.polyline([a,b].map(f=>point(f.geometry.coordinates)),{pane:paneFor("connections"),color:spec.colors.gateway,weight:3,dashArray:spec.lines.historical.dash})
        .bindTooltip(element("span",g.requirements.join(" · "))).addTo(layers);
    }
  }
  if(enabled("historical")){
    for(const row of state.data.relationships || []){
      const a=catalog()[row.origin], b=catalog()[row.destination];
      if([a,b].every(f=>f?.properties.mapId===state.id && f.geometry?.type==="Point")){
        L.polyline([a,b].map(f=>point(f.geometry.coordinates)),{color:row.status==="restricted"?"#ae4b4b":"#967846",
          weight:3,dashArray:"3 6"}).bindTooltip(element("span",row.qualifier)).addTo(layers);
      }
    }
  }
  if(meta.completenessStatus==="unplaced"){
    const entries=Object.values(catalog()).filter(f=>f.properties.mapId===state.id);
    $("annotations").hidden=false;
    $("annotations").append(element("p",entries.length ?
      `Unplaced records: ${entries.map(f=>f.properties.name).join(", ")}` :
      `Known location: ${meta.name}. A site outline remains unavailable.`));
  }
  for(const leg of state.route?.legs || [])if(leg.mapId===state.id && leg.geometry){
    L.polyline(leg.geometry.coordinates.map(point),{pane:paneFor("transport"),color:"#ba621b",weight:5}).addTo(layers);
  }
  if(fit){
    map.invalidateSize();
    map.fitBounds(bounds,{padding:[22,22],animate:false});
  }
  scheduleLabels();
}
function inspect(id,recenter=true){
  const f=catalog()[id];const p=f.properties;
  state.selected=id;
  scheduleLabels();
  if(recenter && p.mapId)selectMap(p.mapId);
  if(recenter && p.mapId && f.geometry?.type==="Point")map.panTo(point(f.geometry.coordinates));
  $("title").textContent=p.name;
  const list=element("dl","");
  for(const [key,value] of [["Category",p.category],["Map",state.data.maps[p.mapId]?.name],
    ["Parent region",catalog()[p.parentRegion]?.properties.name],["Coordinates",f.geometry?.type==="Point"?f.geometry.coordinates.join(", "):f.geometry?.type || "Unplaced"],
    ["Placement",p.placementStatus],["Existence",p.existenceStatus],["Discovery",p.discoveryStatus],["Visit",p.visitStatus],["Exploration",p.explorationStatus],
    ["Ownership",p.ownershipStatus||p.ownerRef],["Engineering group",p.engineeringGroup],["Inspection note",p.note]]){
    if(value)list.append(element("dt",key),element("dd",value));
  }
  const detail=$("detail");detail.replaceChildren(list);
  if(p.localMapId)detail.append(button(`Open ${state.data.maps[p.localMapId].name}`,()=>selectMap(p.localMapId)));
  for(const child of Object.values(state.data.maps).filter(row=>row.parent===p.mapId && row.id!==p.localMapId)){
    detail.append(button(child.name,()=>selectMap(child.id)));
  }
  for(const row of [...Object.values(state.data.routes),...Object.values(state.data.gateways)].filter(r=>[r.origin,r.destination].includes(id))){
    detail.append(element("p",[`${row.origin} → ${row.destination} · ${row.status}`,
      ...(row.evidence?.durations || []).map(item=>item.qualifier)].join(" · ")));
  }
  for(const row of (state.data.relationships||[]).filter(r=>[r.origin,r.destination].includes(id))){
    detail.append(element("p",`${row.status} · ${row.qualifier}`));
  }
  for(const row of p.discoveryEvidence || [])detail.append(element("p",`${row.qualifier} · ${row.source}`));
  for(const path of new Set([p.entityRef,...p.sources].filter(Boolean))){
    const link=element("a",path);
    link.href=`https://github.com/Taifinkaba/shadows-over-vellorin/blob/main/${path}`;
    link.target="_blank";link.rel="noopener noreferrer";
    const line=element("p","");line.append(link);detail.append(line);
  }
  detail.append(button("Set as origin",()=>$("origin").value=id),button("Set as destination",()=>$("destination").value=id));
}
function matchesDiscovery(p){
  const filter=$("discovery-filter").value;
  const visited=["historically-visited","currently-occupied"].includes(p.visitStatus);
  return filter==="all" || filter==="visited"&&visited ||
    filter==="known"&&!visited&&["historically-known","discovered"].includes(p.discoveryStatus) ||
    filter==="partial"&&p.discoveryStatus==="partially-explored" ||
    filter==="unverified"&&p.discoveryStatus==="unverified";
}
function search(){
  const q=$("search").value.toLowerCase().trim();
  const rows=q?Object.values(catalog()).filter(f=>{
    const p=f.properties;
    return matchesDiscovery(p) && [f.id,p.name,p.category,p.parentRegion,state.data.maps[p.mapId]?.name,...(p.aliases||[])]
      .filter(Boolean).some(value=>value.toLowerCase().includes(q));
  }).slice(0,15):[];
  $("results").replaceChildren(...rows.map(f=>button(f.properties.name,()=>inspect(f.id))));
}
function download(name,data){
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  const link=document.createElement("a");link.href=url;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function plan(kind){
  const result=$("route-result");
  try{
    const data=await api(kind,{from:$("origin").value,to:$("destination").value,mode:$("mode").value,optimize:$("optimize").value,planning:$("planning").checked?"1":"0"});
    if(kind==="route"){
      state.route=data;draw(false);
      const path=data.legs.map(leg=>leg.to);
      if(path.length)path.unshift(data.legs[0].from);
      result.replaceChildren(element("p",[`Route ${data.status}`,...path].join(" → ")),
        element("p",`Distance ${data.meters==null?"unknown":(data.meters/1000).toFixed(2)+" km"} · Duration ${data.seconds==null?"unknown":(data.seconds/3600).toFixed(2)+" h"} · Mana ${data.mana??"unknown"} · Cost ${data.cost??"unknown"}`),
        element("p",[data.reason,...(data.requirements||[])].filter(Boolean).join(" · ")));
    }else result.textContent=data.meters==null?data.reason:`${(data.meters/1000).toFixed(2)} km straight line${data.draft?" · draft":""}`;
  } catch(error){result.textContent=error.message;}
}
$("search").addEventListener("input",search);
$("discovery-filter").addEventListener("change",()=>{search();draw(false);});
$("theme").addEventListener("change",()=>draw(false));
$("ashvale-inset").addEventListener("click",()=>{
  if(isHistoric() || !state.data)return;
  selectMap("vellorin");
  const [x,y,w,h]=spec.crop;
  map.fitBounds([point([x,y]),point([x+w,y+h])],{padding:[12,12],animate:false});
});
$("draft").addEventListener("change",()=>{state.route=null;refresh().catch(showError);});
$("edition").addEventListener("change",()=>{
  state.route=null;
  if(isHistoric()){mapOptions();draw(true);}else refresh().catch(showError);
});
$("map-select").addEventListener("change",()=>isHistoric()?draw(false):selectMap($("map-select").value));
$("reset").addEventListener("click",()=>draw(true));
$("fullscreen").addEventListener("click",()=>document.fullscreenElement?document.exitFullscreen():$("map").parentElement.requestFullscreen());
document.addEventListener("fullscreenchange",()=>map.invalidateSize());
$("measure").addEventListener("click",()=>plan("distance"));
$("route").addEventListener("click",()=>plan("route"));
$("export").addEventListener("click",()=>download("worldforge-player.json",state.data));
$("inspect-group").addEventListener("click",async()=>{
  const group=$("group").value;
  state.highlight=group;
  const targets=state.data.groupMaps[group] || [];
  if(!targets.includes(state.id) && targets[0])state.id=targets[0];
  $("draft").checked=!state.data.approvedGroups.includes(group);
  await refresh().catch(showError);
  $("group").value=group;
  showGroupStatus();
  const deps=state.data.dependencies?.[group] || [];
  if(deps.length)$("notice").textContent+=` · Approval prerequisites: ${deps.join(", ")}`;
  const scope=state.data.approvalScopes?.[group];
  if(scope)$("notice").textContent+=` · ${scope.scope} ${scope.limits}`;
});
function showGroupStatus(){
  const approved=state.data.approvedGroups.includes($("group").value);
  $("approval").disabled=approved;
  $("approval-revision").textContent=`${approved?"Approved":"Pending"} · SHA-256 ${state.data.revision}`;
}
$("group").addEventListener("change",showGroupStatus);
$("approval").addEventListener("click",()=>{
  if(state.data.approvedGroups.includes($("group").value))return;
  const {featureId,...checkpoint}=state.data.checkpoint;
  download("worldforge-approval-request.json",{proposalId:state.data.proposalId,revision:state.data.revision,
    groups:[$("group").value],status:"requested",approvalRef:"",checkpoint});
});
for(const [id,status] of [["request-changes","changes-requested"],["defer","deferred"]]){
  $(id).addEventListener("click",()=>{
    const {featureId,...checkpoint}=state.data.checkpoint;
    download("worldforge-review-feedback.json",{proposalId:state.data.proposalId,revision:state.data.revision,
      groups:[$("group").value],status,reason:$("feedback").value,checkpoint,permanentApproval:false});
  });
}
function showError(error){$("notice").textContent=error.message;}
refresh().catch(showError);
