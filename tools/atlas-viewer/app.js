const $ = id => document.getElementById(id);
const state = {data:null, id:"vellorin", highlight:null, selected:null, route:null};
const map = L.map("map", {crs:L.CRS.Simple, minZoom:-5, maxZoom:4, zoomSnap:.25});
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
  L.rectangle(bounds,{color:"#775639",weight:1,fillColor:"#cbb583",fillOpacity:.22,interactive:false}).addTo(layers);
  if(enabled("grid")) for(let n=1;n<10;n++){
    L.polyline([[0,meta.bounds[0]*n/10],[h,meta.bounds[0]*n/10]],{color:"#615b49",weight:1,interactive:false}).addTo(layers);
    L.polyline([[h*n/10,0],[h*n/10,meta.bounds[0]]],{color:"#615b49",weight:1,interactive:false}).addTo(layers);
  }
  const categoryLayer={city:"settlement",capital:"settlement",land:"terrain",elevation:"terrain",forest:"terrain",
    territory:"borders",administrative:"borders",river:"water",realm:"gateway",arcane:"terrain",unresolved:"discovery"};
  const color={land:"#dbc696",water:"#5b8ba4",river:"#428097",territory:"#a26340",forest:"#708759",
    terrain:"#909868",elevation:"#807668",gateway:"#3d7c83",celestial:"#68598a",property:"#965932",
    owned:"#5e824d",expansion:"#b67833",administrative:"#397981"};
  const engineering={"phase-vi-test":"#a4719d","combat-obelisk":"#973842","spectator-protection":"#3e8196",
    stabilization:"#5c8350","combat-containment":"#ce783e",primary:"#c37a1b",secondary:"#5964a6",outer:"#39867e"};
  for(const f of Object.values(catalog())){
    const p=f.properties;
    if(!matchesDiscovery(p) || !f.geometry || p.mapId!==state.id || (!enabled("proposed") && p.placementStatus==="proposed")
       || (!enabled("historical") && p.atlasStatus==="historical"))continue;
    const filter=categoryLayer[p.category]||p.category;
    if(filters[filter]&&!enabled(filter) || p.engineeringGroup&&!enabled("engineering"))continue;
    const stroke=engineering[p.engineeringGroup]||color[p.category]||"#634934";
    const isCurrent=state.data.checkpoint?.featureId===f.id;
    const options={color:state.highlight===p.proposalGroup?"#e58b20":stroke,weight:2,fillColor:isCurrent?"#ecad37":stroke,
      fillOpacity:.45,dashArray:p.placementStatus==="proposed"?"5 4":null};
    const drawGeometry=L.geoJSON(f,{coordsToLatLng:point,style:()=>options,
      pointToLayer:(_,xy)=>L.circleMarker(xy,{...options,radius:isCurrent?10:5,fillOpacity:.85})});
    const ring=f.geometry.type==="Polygon" && f.geometry.coordinates[0];
    const showArea=ring && meta.scale && ["owned","expansion"].includes(p.category);
    const doubledArea=showArea && ring.slice(1).reduce((sum,[x,y],i)=>sum+ring[i][0]*y-x*ring[i][1],0);
    const acres=showArea && Math.abs(doubledArea)*meta.scale.metersPerUnit**2/(2*4046.8564224);
    const title=showArea?`${p.name} · ${acres.toFixed(2)} draft acres`:p.name;
    drawGeometry.bindTooltip(element("span",isCurrent?`★ ${title}`:title));
    drawGeometry.on("click",()=>inspect(f.id,false));
    drawGeometry.addTo(layers);
    if(enabled("discovery") && p.discoveryStatus==="discovered" && f.geometry.type==="Point"){
      L.circleMarker(point(f.geometry.coordinates),{radius:13,color:"#597345",fill:false,weight:1,interactive:false}).addTo(layers);
    }
  }
  for(const r of Object.values(state.data.routes)){
    if(r.mapId!==state.id || !r.geometry || (!enabled("proposed")&&r.placementStatus==="proposed")
       || (!enabled("historical")&&r.status==="historical")
       || !enabled(r.routeType?.includes("trail")?"trail":"road"))continue;
    L.polyline(r.geometry.coordinates.map(point),{color:"#845537",weight:2,dashArray:r.status==="verified"?null:"5 5"})
      .bindTooltip(element("span",[`${r.origin} → ${r.destination} · ${r.status}`,
        ...(r.evidence?.durations || []).map(row=>row.qualifier)].join(" · "))).addTo(layers);
  }
  if(enabled("gateway"))for(const g of Object.values(state.data.gateways)){
    const a=catalog()[g.origin], b=catalog()[g.destination];
    if(a.properties.mapId===state.id && b.properties.mapId===state.id && a.geometry && b.geometry
       && (enabled("proposed") || [a,b].every(f=>f.properties.placementStatus!=="proposed"))){
      L.polyline([a,b].map(f=>point(f.geometry.coordinates)),{color:"#287982",weight:4,dashArray:g.bidirectional?null:"3 7"})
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
    L.polyline(leg.geometry.coordinates.map(point),{color:"#ba621b",weight:5}).addTo(layers);
  }
  if(fit){
    map.invalidateSize();
    map.fitBounds(bounds,{padding:[22,22]});
  }
}
function inspect(id,recenter=true){
  const f=catalog()[id];const p=f.properties;
  state.selected=id;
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
