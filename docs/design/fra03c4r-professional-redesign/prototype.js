"use strict";
// The light-gold comparison is opt-in and leaves the default palette alone.
const lightGold = new URLSearchParams(location.search).get("palette") === "light-gold";
if (lightGold) document.documentElement.dataset.palette = "light-gold";

const symbols = {
  brand:"M12 2c0 6-3 9-9 10 6 1 9 4 9 10 1-6 4-9 9-10-5-1-8-4-9-10Z",
  home:"m3 10 9-7 9 7v10H3z M9 20v-6h6v6",
  discover:"M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20 M15 9l-2 5-5 2 2-5z",
  stylist:"M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z",
  wardrobe:"m3 19 9-6 9 6H3z M12 13v-2c0-2 3-2 3-4a3 3 0 0 0-6 0",
  profile:"M12 11a4 4 0 1 0 0-8a4 4 0 1 0 0 8 M4 21a8 8 0 0 1 16 0",
  arrow:"M4 12h15m-6-6 6 6-6 6",back:"M20 12H5m6-6-6 6 6 6",
  search:"M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z",
  plus:"M12 5v14M5 12h14", close:"m6 6 12 12M18 6 6 18",
  filter:"M3 7h18M3 17h18M8 4v6m8 4v6",check:"m4 12 5 5L20 6",
  photo:"M3 5h18v14H3z M3 17l5-5 4 3 4-5 5 5 M8 8h.1",
  calendar:"M3 6h18v15H3z M7 3v5m10-5v5M3 11h18",
  edit:"m4 16 12-12 4 4L8 20H4z M14 6l4 4",
  saved:"M6 3h12v18l-6-4-6 4z", swap:"M3 8h17m-5-4 5 4-5 4M21 16H4m5-4-5 4 5 4"
};

const tabs = ["Home","Discover","Stylist","Wardrobe","Profile"];
const codes = tabs.map(x=>x.toLowerCase());
const garments = [
  {name:"Ivory Oxford",category:"Tops",color:"Cream",material:"Cotton",slot:0,art:0},
  {name:"Charcoal trousers",category:"Bottoms",color:"Charcoal",material:"Wool blend",slot:1,art:1},
  {name:"Olive chore jacket",category:"Layers",color:"Olive",material:"Cotton twill",slot:2,art:2},
  {name:"Brown penny loafers",category:"Shoes",color:"Brown",material:"Leather",slot:3,art:3},
  {name:"Sand knit tee",category:"Tops",color:"Beige",material:"Cotton knit",slot:0,art:4},
  {name:"Slate chinos",category:"Bottoms",color:"Grey",material:"Cotton",slot:1,art:5},
];
const stories = [
  {title:"Quiet layers",note:"Inspiration · soft tailoring",image:"discover_hero_quiet_luxury.jpg",desc:"A long coat and tonal layers give this editorial look an easy silhouette."},
  {title:"The modern classic",note:"Inspiration · workwear",image:"discover_look_modern_classics.jpg",desc:"A white shirt and dark trousers make a simple starting point for work."},
  {title:"City minimal",note:"Inspiration · everyday",image:"discover_look_urban_minimal.jpg",desc:"Relaxed proportions and a pared-back palette for a day in the city."}
];
const choices = {occasion:["Casual","Office","Date","Party","Travel"],mood:["Minimal","Bold","Classic","Eclectic"],fit:["Slim","Relaxed","Tailored"],palette:["Monochrome","Warm","Cool"]};
const demoWeather={temperature:"19°C", condition:"Partly cloudy", dateHint:"14°C after sunset"};
const catalog=[
  {name:"Tailored wool coat",label:"Outerwear",price:350,image:"discover_item_wool_coat.jpg"},
  {name:"Low-profile trainers",label:"Footwear",price:null,image:"discover_item_samba.jpg"},
  {name:"Classic watch",label:"Accessories",price:null,image:"discover_cat_accessories.jpg"}
];
const defaults = {occasion:"Casual",mood:"Confident",fit:"Regular",palette:"Monochrome"};
const blank = ()=>({query:"",occasion:"",mood:"",fit:"",palette:"",event:false,preferred:null,weather:""});
const styleProfile = {name:"Avery Rao",occasion:"Office",colors:"Earth tones",goal:"Make more of the clothes I own"};
const example = {ids:[0,1,2,3],request:{occasion:"Office",mood:"Classic",fit:"Tailored",palette:"Monochrome"},alternative:0};
const state = {page:"home",home:"today",discover:"For You",query:"",filter:"All pieces",search:"",sort:"Added order",answer:null,dream:[4,5,2,3],draft:blank(),outfit:structuredClone(example),preferred:null,profile:{...styleProfile},saved:[],items:garments.map((_,id)=>id),guest:false,editing:null,budget:null,budgetScope:"Item cap"};
const main = document.getElementById("content");
const dialog = document.getElementById("dialog");
const announcement = document.getElementById("announcement");
let opener, toastTimer;
const esc = value=>String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[ch]);
const icon = name=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${symbols[name]||symbols.arrow}"/></svg>`;
const image = (src,alt="")=>`<img src="media/${src}" alt="${esc(alt)}" decoding="async">`;
const attr = (type,data)=>`data-action="${type}"${data===undefined?"":` data-value="${esc(data)}"`}`;
const button = (label,action,data,kind="primary",glyph="")=>`<button type="button" class="btn ${kind}" ${attr(action,data)}>${glyph?icon(glyph):""}${label}</button>`;
const textButton = (label,action,data,glyph="")=>`<button type="button" class="text-btn" ${attr(action,data)}>${glyph?icon(glyph):""}${label}</button>`;
const selection = (label,action,data,active)=>`<button type="button" class="chip" aria-pressed="${active}" ${attr(action,data)}>${label}</button>`;
const row = (title,detail,action,data,ico="")=>`<button type="button" class="rowlink" ${attr(action,data)}>${ico?icon(ico):""}<span><strong>${title}</strong><small>${detail}</small></span>${icon("arrow")}</button>`;
const heading = (title,copy="",extra="")=>`<header class="heading"><div><h1>${title}</h1>${copy?`<p>${copy}</p>`:""}</div>${extra}</header>`;
const section = (title,body,extra="")=>`<section class="section"><div class="section-head"><h2>${title}</h2>${extra}</div>${body}</section>`;
const nav = ()=>tabs.map((name,i)=>`<a href="#${codes[i]}" class="nav-link"${activeTab()===codes[i]?' aria-current="page"':""}>${icon(codes[i])}<span>${name}</span></a>`).join("");
const activeTab = ()=>codes.includes(state.page)?state.page:({entry:"home",builder:"stylist",result:"stylist",saved:"profile",archive:"profile"})[state.page]||"home";
const foot = ()=>`<footer class="spec"><span>Design prototype · Fictional account and wardrobe</span><span><a href="#system">Design system</a> · ${textButton("Preview scenarios","scenarios")}</span></footer>`;
const back = (label,where)=>`<div class="breadcrumb">${textButton(label,"go",where,"back")}</div>`;

function garmentArt(garment){
  if(garment.photo)return `<div class="garment-art user-photo"><img src="${esc(garment.photo)}" alt=""></div>`;
  if(garment.art===null)return `<div class="empty-art">${icon("wardrobe")}<span class="small">No photo</span></div>`;
  const x=(garment.art%3)*50, y=Math.floor(garment.art/3)*100;
  return `<div class="garment-art" style="--gx:${x}%;--gy:${y}%" aria-hidden="true"></div>`;
}
function piece(id,action="garment",type="inventory"){
  const garment=garments[id];
  return `<button type="button" class="product" ${attr(action,id)}>${garmentArt(garment)}<h3>${esc(garment.name)}</h3>${type==="inventory"?`<p>${garment.category} · ${esc(garment.color)}</p>`:""}</button>`;
}
function pieces(ids,type="inventory"){
  return `<div class="${type==="inventory"?"grid":"outfit-grid"}">${ids.map(id=> id===null?`<div class="empty-art">Choose a piece</div>`:piece(id,"garment",type)).join("")}</div>`;
}
function hero(title,label,copy,src,cta,action,data,extra=""){
  return `<section class="hero"><div class="hero-media">${image(src)}<span class="credit">Editorial inspiration</span></div><div class="hero-copy"><span class="eyebrow">${label}</span>${extra}<h2>${title}</h2><p>${copy}</p>${button(cta,action,data,"primary","arrow")}</div></section>`;
}
function coreActions(){
  const options=[
    ["Build an outfit","Style the clothes you own","start",undefined,"wardrobe"],
    ["Find my hairstyle","Explore cuts and styling","preview","Hairstyle","profile"],
    ["Scan my outfit","Get feedback on a look","preview","Outfit Scan","photo"]
  ];
  return `<div class="core-grid">${options.map(([label,detail,action,value,ico])=>`<button type="button" class="core-action" ${attr(action,value)}><span class="core-icon">${icon(ico)}</span><span><strong>${label}</strong><small>${detail}</small></span>${icon("arrow")}</button>`).join("")}</div>`;
}
function weatherBadge(){
  return `<div class="weather-badge"><strong>${demoWeather.temperature}</strong><span>${demoWeather.condition} · Example weather</span></div>`;
}
function home(){
  const mode=state.home;
  const owner=!["guest","returning"].includes(mode);
  const title=owner?`Good morning, ${esc(state.profile.name.split(" ")[0])}.`:mode==="returning"?"Welcome back.":"Get dressed with more ease.";
  const description=mode==="empty"?"Start with one piece you already own.":mode==="incomplete"?"Explore an outfit or review your style preferences when it suits you.":owner?"A look for today, and a place to start with what you own.":"Explore outfit ideas and make more of the clothes you own.";
  let content=hero("City layers",mode==="today"?"Today’s Look":"An idea to try","A crisp shirt, relaxed tailoring and an easy outer layer.", "wp1_city_layers_v1_768.webp",mode==="today"?"See Today’s Look":"Explore the look","today",owner?weatherBadge():"");
  if(mode==="empty")content=`<section class="direction"><div class="copy"><h2>Start with one piece.</h2><p>Make an outfit from the clothes you know and wear.</p>${button("Add a garment","add",undefined,"light","plus")}</div>${image("wp3_wardrobe_layers_v1_768.webp")}</section>`+section("Inspiration",content);
  if(mode==="incomplete")content=`<div class="notice"><strong>Your style, at your pace</strong><p>You can review what’s stored or keep browsing.</p>${textButton("Review preferences","profile-edit")}</div>`+section("An idea for today",content);
  const resume=state.draft.query||Object.keys(choices).some(k=>state.draft[k])?row("Continue your outfit","Return to the draft you started.","go","builder","stylist"):"";
  const plans=`<div class="rowlist">${row("Plan a date look","Set the occasion and plan from your wardrobe.","date-plan",undefined,"calendar")}${row("Dress for the weather","Start with today’s example conditions.","weather-build",undefined,"wardrobe")}${owner?row("Friday dinner","Open your existing event.","event",undefined,"calendar"):""}</div>`;
  const streak=owner?`<div class="streak"><div><h3>Daily style streak</h3><p><strong>3 days</strong> · Example activity</p></div><div class="streak-days" aria-label="Illustrative week: three recorded days">${["M","T","W","T","F","S","S"].map((day,i)=>`<span class="${i<3?"logged":""}">${day}${i<3?" ✓":""}</span>`).join("")}</div></div>`:"";
  return heading(title,description)+section("Style shortcuts",coreActions())+content+`<div class="two">${section("Make a plan",plans)}${streak?section("Style activity",streak):""}</div>${resume?'<div class="rowlist">'+resume+'</div>':""}`;
}
function discover(){
  const displayStories=state.discover==="Trending"?[stories[2],stories[0],stories[1]]:stories;
  const storyMarkup=displayStories.map(s=>`<button type="button" class="story" ${attr("story",stories.indexOf(s))}><div class="frame">${image(s.image)}</div><h3>${s.title}</h3><small>${s.note}</small></button>`).join("");
  return heading("Discover","Explore outfit ideas, style edits and pieces you might want to try.")+
  `<div class="segment" aria-label="Discover views">${["For You","Trending","Complete Looks"].map(x=>`<button type="button" aria-pressed="${x===state.discover}" ${attr("discover",x)}>${x}</button>`).join("")}</div>
  <form class="filterbar" id="discover-search"><label class="search">${icon("search")}<input name="search" value="${esc(state.query)}" aria-label="Search Discover" placeholder="Search Discover"></label><button class="icon-btn search-submit" aria-label="Run search">${icon("arrow")}</button>${button("Filters","discover-filter",undefined,"secondary","filter")}</form>`+
  (state.query?discoverResults():state.discover==="Complete Looks"?completePanel():section("Shop the edit",productPanel(),textButton("Budget","budget",undefined,"filter"))+section("Style inspiration",`<div class="story-grid story-strip" aria-label="Editorial looks">${storyMarkup}</div>`))+
  section("Make it your own",`<div class="two"><div class="panel"><h3>Style Battles</h3><p>Compare two looks and choose what you’d wear.</p>${textButton("Choose a look","battle",undefined,"arrow")}</div><div class="panel"><h3>Dream Outfit</h3><p>Put together an illustrative outfit.</p>${textButton("Edit your draft","dream",undefined,"arrow")}</div></div>`,textButton("Budget","budget",undefined,"filter"));
}
function discoverResults(){
  const term=state.query.toLowerCase();
  const found=stories.map((s,i)=>({s,i})).filter(({s})=>[s.title,s.note,s.desc].join(" ").toLowerCase().includes(term));
  return `<div class="notice"><strong>Results for “${esc(state.query)}”</strong>${textButton("Clear search","discover-clear")}</div><div class="rowlist">${found.map(({s,i})=>row(s.title,s.note,"story",i)).join("")}${term.includes("coat")?row("Wool coat","Catalog · ₹350 INR example","offer"):""}${!found.length&&!term.includes("coat")?"<p>No matching examples.</p>":""}</div>`;
}
function productPanel(){
  const products=state.discover==="Trending"?[catalog[1],catalog[0],catalog[2]]:catalog;
  const visible=products.filter(item=>state.budget===null||state.budgetScope!=="Item cap"||(item.price!==null&&item.price<=state.budget));
  return visible.length?`<div class="shop-grid">${visible.map(item=>`<button class="story shop-card" type="button" ${attr("offer",catalog.indexOf(item))}><div class="frame">${image(item.image)}</div><div class="shop-meta"><small>${item.label}</small><h3>${item.name}</h3><strong>${item.price===null?"Price unavailable":"₹350 INR"}</strong><span class="shop-link">View product ${icon("arrow")}</span></div></button>`).join("")}</div>`:`<div class="notice"><strong>No products in this example fit your cap.</strong><p>Items with unknown prices or currencies aren’t included in cap-qualified results.</p>${textButton("Edit budget","budget")}</div>`;
}
function completePanel(){
  const eligible=state.budget===null||state.budgetScope!=="Outfit subtotal cap"||state.budget>=350;
  return eligible?`<div class="two"><div class="panel"><h3>Office layers</h3><p>Owned example pieces only · no catalog purchase in this look</p>${textButton("View illustrative look","go","result")}</div><div class="panel"><h3>One extra layer</h3><p>Owned Oxford + catalog coat · ₹350 INR catalog acquisition subtotal</p>${textButton("Review catalog offer","offer")}</div></div>`:`<div class="notice"><strong>No catalog sets in this example fit your cap.</strong><p>Owned pieces don’t count toward the catalog acquisition subtotal.</p>${textButton("Edit budget","budget")}</div>`;
}
function stylist(){
  const tasks=[
    ["Beard and grooming","Choose supported manual or photo inputs.","Grooming","edit"],
    ["Understand my appearance","Review available, estimated and confirmed information.","Appearance","profile"],
    ["Review analysis history","Find earlier owner-scoped results.","Analysis history","saved"]
  ];
  return heading("Your stylist","Start with the styling help you use most.")+coreActions()+
  `<div class="two">${section("Explore a styling task",`<div class="rowlist">${tasks.map(x=>row(x[0],x[1],"preview",x[2],x[3])).join("")}</div>`)}${section("Planning and help",`<div class="rowlist">${row("Plan a date look","Start with a date-night occasion.","date-plan",undefined,"calendar")}${row("Dress for the weather","Use the example conditions.","weather-build",undefined,"wardrobe")}${row("Style an event","Use an existing event as context.","event",undefined,"calendar")}${row("Ask Stylist","Open a styling consultation.","ask",undefined,"stylist")}${row("Try-on","Availability depends on the provider.","preview","Try-on","wardrobe")}</div>`)}</div>`;
}
function inventory(){
  return state.items.filter(id=>(state.filter==="All pieces"||garments[id].category===state.filter)&&garments[id].name.toLowerCase().includes(state.search.toLowerCase())).sort((a,b)=>state.sort==="Name A–Z"?garments[a].name.localeCompare(garments[b].name):0);
}
function wardrobe(){
  const ids=inventory(), empty=state.items.length===0;
  return heading("Your wardrobe",state.guest?"Example wardrobe on this device.":"A demo collection using synthetic garment photos.",
  `<div class="actions">${button("Add garment","add",undefined,"secondary","plus")}${button("Take a photo","photo-add",undefined,"secondary","photo")}${button("Build an outfit","start",undefined,"primary","arrow")}</div>`)+
  `<form id="wardrobe-search" class="filterbar"><label class="search">${icon("search")}<input name="search" value="${esc(state.search)}" placeholder="Find a garment" aria-label="Find a garment"></label><button class="icon-btn search-submit" aria-label="Run search">${icon("arrow")}</button>${button("Sort","sort",undefined,"secondary","filter")}</form>
  <div class="filterbar category-strip" aria-label="Garment categories">${["All pieces","Tops","Bottoms","Layers","Shoes"].map(x=>selection(x,"filter",x,x===state.filter)).join("")}</div>`+
  (empty?`<div class="notice"><h3>Add your first garment</h3><p>You can start with manual entry. A photo is optional.</p>${textButton("Add garment","add",undefined,"plus")}</div>`:ids.length?pieces(ids):`<div class="notice"><h3>No matching garments</h3><p>Try a different search or category.</p>${textButton("Clear filters","filter-clear")}</div>`)+
  section("Garment care and intake",`<div class="rowlist">${row("Import from a photo","Review extracted pieces before saving.","preview","Garment extraction","photo")}${row("Wear history and insights","Review recorded wear and wardrobe information.","preview","Wear history","calendar")}</div>`);
}
function profile(){
  const initials=state.profile.name.split(/ +/).slice(0,2).map(s=>s[0]).join("");
  return heading("Your style profile","Review what you’ve shared and the looks you’ve kept.")+
  `<section class="profile-head"><span class="monogram" aria-hidden="true">${esc(initials)}</span><div><h2>${esc(state.profile.name)}</h2><p>${state.guest?"Guest preview":"Example member"}</p></div><div class="profile-actions">${textButton("Edit profile","profile-edit",undefined,"edit")}${textButton("Saved Looks","go","saved","saved")}</div></section>
  <div class="two">${section("Personal style",`<div class="style-box"><h3>Style DNA</h3><p>Your confirmed preferences</p><div class="filterbar"><span class="chip">${esc(state.profile.occasion||"Occasion cleared")}</span><span class="chip">${esc(state.profile.colors||"Colors cleared")}</span></div></div><div class="rowlist">${row("Preferences and goals","Review, correct or clear your choices.","profile-edit",undefined,"edit")}${row("Current appearance","Review what’s known and how it was assessed.","appearance",undefined,"profile")}${row("Lifestyle and constraints","Review relevant routines and preferences.","preview","Lifestyle and constraints")}</div>`)}
  ${section("Privacy and settings",`<div class="rowlist">${row("Learning and privacy","Manage information and suggestion controls.","preview","Learning and privacy")}${row("Account and settings","Account, subscription and support.","preview","Account and settings")}</div>`)}</div>`;
}
function result(snapshot=null){
  const look=snapshot||state.outfit, r=look.request;
  const conf=r.occasion==="Office";
  const label=snapshot?"Saved outfit":look.alternative?"Alternative outfit":"Your outfit";
  const selected=look.ids.map(id=>garments[id].name);
  const reason=conf?"The request and your confirmed Office preference share the same occasion. This example received no points for that occasion.":`You asked for ${esc(r.occasion.toLowerCase())}. This fixture contains no positive evidence for that occasion.`;
  const controls=snapshot?button("Remove saved look","remove-saved",snapshot.key,"secondary"):state.saved.some(s=>signature(s)===signature(look))?button("View in Saved Looks","go","saved","primary","saved"):button("Save outfit","save",undefined,"primary","saved");
  return back(snapshot?"Back to Saved Looks":"Back to Outfit Builder",snapshot?"saved":"builder")+heading(label,snapshot?"Archived snapshot · example saved in this session.":"A suggested combination from the example wardrobe.")+
  `<div class="result-grid"><div class="result-pieces">${pieces(look.ids,"outfit")}</div><div class="result-context"><p class="eyebrow">${snapshot?"Original request":"Requested context"}</p><h2>${esc(r.occasion)} layers</h2><p>${esc([r.mood,r.fit,r.palette].join(" · "))}</p>${r.weather?`<p>Example weather: ${esc(r.weather)}</p>`:""}</div>
  <div class="result-note"><h3>${snapshot?"Archived explanation":"Why these pieces"}</h3><p>${reason}</p><p>All ${selected.length} pieces belong to the example wardrobe.</p><details><summary>Compatibility and limits</summary><p>Compatibility example: 43 / 100 on the normalized scale. Occasion contribution: 0 points. This fixture does not calculate a new score after changes.</p></details></div>
  <div class="action-bottom">${controls}${snapshot?"":`<div class="actions">${button("Alternatives","alternatives",undefined,"secondary")}${button("Swap a piece","swap",undefined,"secondary","swap")}</div>`}</div></div>`;
}
function signature(look){return JSON.stringify([look.ids,look.request]);}
function render(moveFocus=false){
  main.dataset.screen=state.page;
  const views={home,discover,stylist,wardrobe,profile,result,builder,saved,archive,entry,system};
  const content=(views[state.page]||home)();
  document.getElementById("mast").innerHTML=`<div class="mast-in"><a class="word" href="#home" aria-label="Fansivibe Home">${icon("brand")}Fansivibe</a><nav class="desktop" aria-label="Primary navigation">${nav()}</nav><div class="mast-actions">${textButton("Ask Stylist","ask",undefined,"stylist")}${`<button class="icon-btn" aria-label="Preview scenarios" ${attr("scenarios")}>${icon("profile")}</button>`}</div></div>`;
  document.getElementById("bottom").innerHTML=nav();
  main.innerHTML=`<div class="wrap">${content}${foot()}</div>`;
  document.title=`${({result:"Recommendation",system:"Design System"})[state.page]||state.page[0].toUpperCase()+state.page.slice(1)} · Fansivibe`;
  if(moveFocus)main.focus({preventScroll:true});
}

function selectField(name,label,values,current,blankLabel="Choose"){
  return `<label>${label}<select name="${name}"><option value="">${blankLabel}</option>${values.map(v=>`<option${v===current?" selected":""}>${esc(v)}</option>`).join("")}</select></label>`;
}
function fallback(){
  if(!state.draft.query.trim())return "";
  const missing=Object.keys(choices).filter(k=>!state.draft[k]).map(k=>defaults[k]);
  return missing.length?`<div class="notice"><strong>Defaults used for blank choices</strong><p>${missing.join(" · ")}</p></div>`:"";
}
function builder(){
  const valid=state.draft.query.trim()||Object.keys(choices).every(k=>state.draft[k]);
  return back("Back to wardrobe","wardrobe")+heading("Build an outfit","Describe what you want, or choose all four options.")+
  `<div class="two"><form id="builder-form" class="form"><label>Describe the outfit <small>Optional if all four choices are selected</small><textarea name="query" maxlength="300" placeholder="Something comfortable for coffee after work">${esc(state.draft.query)}</textarea></label><div class="form fields">${selectField("occasion","Occasion",choices.occasion,state.draft.occasion)}${selectField("mood","Mood",choices.mood,state.draft.mood)}${selectField("fit","Fit",choices.fit,state.draft.fit)}${selectField("palette","Color palette",choices.palette,state.draft.palette)}</div><div id="fallback">${fallback()}</div><div class="actions"><button class="btn primary" type="submit"${valid?"":" disabled"}>Build an outfit ${icon("arrow")}</button></div></form><aside class="panel"><h3>Your starting point</h3><p>${state.draft.event?"Friday dinner · Date preselected when supported.":"The example result uses pieces from your wardrobe."}</p>${state.draft.preferred===null?"":`<p>Preferred piece: <strong>${esc(garments[state.draft.preferred].name)}</strong></p>`}${state.draft.weather?`<p><strong>Example weather:</strong> ${esc(state.draft.weather)}</p>`:""}${textButton("Review wardrobe","go","wardrobe")}</aside></div>`;
}
function saved(){
  const content=state.saved.length?`<div class="grid">${state.saved.map(look=>`<button type="button" class="product" ${attr("open-saved",look.key)}>${garmentArt(garments[look.ids[0]])}<h3>${esc(look.request.occasion)} layers</h3><p>Historical snapshot · Saved in this session</p></button>`).join("")}</div>`:`<div class="notice"><h3>No Saved Looks yet</h3><p>Build an outfit and save the combination you want to keep.</p>${textButton("Build an outfit","start",undefined,"arrow")}</div>`;
  return back("Back to Profile","profile")+heading("Saved Looks","Revisit outfits you chose to keep.")+content;
}
function archive(){
  const look=state.saved.find(s=>s.key===state.archive);
  return look?result(look):heading("Saved look unavailable","Open Saved Looks and choose a record.")+button("Saved Looks","go","saved");
}
function entry(){
  return heading("Find more to wear.","Explore ideas, create outfits from your own clothes and find styling help when you need it.")+
  hero("Make it yours","Welcome","Start with inspiration. Add a photo only if you want to use a supported photo tool.","discover_look_urban_minimal.jpg","Continue as guest","start-guest")+
  section("Have an account?",`<div class="actions">${button("Sign in","auth","sign-in","secondary")}${button("Create account","auth","register","secondary")}${textButton("See onboarding options","preview","Optional onboarding")}</div>`);
}
function system(){
  const colors=lightGold ? [["Ivory","#fcfaf5"],["Ink","#2d2520"],["Antique gold","#70501d"],["Champagne","#f0e4cb"],["Surface","#f4eee2"],["Border","#ded2bd"],["Caution","#795018"],["Paper","#fffefa"]] : [["Canvas","#fbfaf6"],["Ink","#222a24"],["Forest","#214637"],["Sage","#e0e8d6"],["Wash","#f0eee6"],["Clay","#934b38"],["Success","#276144"],["Caution","#7f531f"]];
  return heading("Design system","Proposed styles for visual review.")+
  section("Color",`<div class="swatches">${colors.map(([name,code])=>`<div><div class="swatch" style="background:${code}"></div><strong>${name}</strong><p class="small">${code}</p></div>`).join("")}</div>`)+
  `<div class="two">${section("Type",`<div class="panel"><h1>City layers.</h1><h2>Editorial titles</h2><p>Inter supports controls, outfit details and readable body text.</p></div>`)}${section("Actions and selection",`<div class="actions">${button("Primary action","go","builder")}${button("Secondary","go","wardrobe","secondary")}</div><div class="filterbar">${selection("Selected","go","wardrobe",true)}${selection("Available","go","discover",false)}${textButton("Save a look","go","result", "saved")}</div><form class="form"><label>Optional detail<input placeholder="Describe what you want"></label></form>`)}</div>`+
  `<div class="two">${section("Garments and outfits",pieces([0,1,2,3],"outfit"))}${section("States",`<div class="dialog-body"><div class="notice"><strong>Saved to Saved Looks</strong><p>Success is confirmed after the operation returns.</p></div><div class="notice warning"><strong>We couldn’t confirm the save</strong><p>Check Saved Looks before trying again.</p></div><div class="panel"><strong>Loading wardrobe…</strong><p>Keep input and scope while the request is pending.</p></div><div class="panel"><strong>No matching garments</strong><p>Offer clear filters or an appropriate next action.</p></div></div>`)}</div>`;
}

function navigate(page){
  if(location.hash==="#"+page){
    state.page=page;render(true);scrollTo(0,0);
  }else location.hash=page;
}
function showModal(title,content){
  if(!dialog.open)opener=document.activeElement;
  dialog.innerHTML=`<div class="dialog-head"><h2 id="dialog-title">${title}</h2><button type="button" class="icon-btn" aria-label="Close dialog" ${attr("close")}>${icon("close")}</button></div><div class="dialog-body">${content}</div>`;
  if(!dialog.open)dialog.showModal();
  dialog.querySelector('[data-action="close"]').focus();
}
function announce(message){
  clearTimeout(toastTimer);
  announcement.textContent=message;
  toastTimer=setTimeout(()=>announcement.textContent="",3000);
}
dialog.addEventListener("close",()=>{if(opener?.isConnected)opener.focus();opener=null;});

function garmentDialog(id){
  const g=garments[id];
  showModal(esc(g.name),garmentArt(g)+
  `<p><strong>${g.category}</strong> · ${esc(g.color)}${g.material?` · ${esc(g.material)}`:""}</p><p>Example owned piece. ${g.art===null?"No photo was provided.":"Synthetic garment photo."}</p><div class="actions">${button("Build with this piece","preferred",id,"primary","arrow")}${button("Edit","edit-garment",id,"secondary")}</div>${row("Log a wear","Review and confirm a demo wear entry.","wear",id)}${row("Remove garment","Confirmation required.","remove",id)}`);
}
const typesByCategory={Tops:["Button-Down","T-Shirt","Polo","Sweater"],Bottoms:["Trousers","Jeans","Chinos","Shorts"],Layers:["Jacket","Blazer","Coat","Cardigan"],Shoes:["Loafers","Sneakers","Boots","Oxfords"]};
const colors=["Black","White","Navy","Charcoal","Grey","Beige","Brown","Olive","Cream"];
function selectGarmentType(category,value=""){
  return `<option value="">Choose</option>${typesByCategory[category].map(type=>`<option${type===value?" selected":""}>${type}</option>`).join("")}`;
}
function garmentForm(id=null,cameraFirst=false){
  state.editing=id;
  const g=id===null?null:garments[id], category=g?.category||"Tops";
  showModal(g?"Edit garment":"Add a garment",`<form id="add-form" class="form">
    ${selectField("category","Category",Object.keys(typesByCategory),category)}
    <label>Garment type<select name="type" required>${selectGarmentType(category,g?.type||"")}</select></label>
    <label>Color<select name="color" required><option value="">Choose</option>${colors.map(v=>`<option${v===g?.color?" selected":""}>${v}</option>`).join("")}</select></label>
    <label>Material <small>Optional</small><input name="material" maxlength="40" value="${esc(g?.material||"")}"></label>
    <div class="photo-field"><label>${cameraFirst?"Take a photo":"Garment photo · Optional"}<input name="photo" type="file" accept="image/*" capture="environment"></label><p class="small">Use your camera on supported phones or choose an image. It stays in this preview session.</p><img id="garment-photo-preview" hidden alt="Selected garment photo"><p id="photo-error" class="small" role="status"></p></div>
    <button class="btn primary" type="submit">Save garment</button></form>`);
}
function battle(){
  const labels=["Soft tailoring","Relaxed layers"];
  showModal("Which would you wear?",`<p>Choose a look or skip this comparison. A choice here is an example response.</p>
  <div class="story-grid battle-grid">${labels.map((x,i)=>`<button type="button" class="story" aria-pressed="${state.answer===x}" ${attr("battle-answer",x)}><div class="frame">${image(i===0?"wp4_combination_a_640.webp":"wp4_combination_b_640.webp")}</div><h3>${x}</h3></button>`).join("")}</div>${state.answer?`<div class="notice" role="status">${esc(state.answer)} selected</div>`:""}${textButton("Skip for now","close")}`);
}
function dream(){
  showModal("Dream Outfit",`<p>Mix and match illustration pieces. This draft has no price or stock status.</p>
  <div class="outfit-grid">${state.dream.map((id,i)=>`<button type="button" class="product" ${attr("dream-slot",i)}>${garmentArt(garments[id])}<h3>${esc(garments[id].name)}</h3><p>Change piece</p></button>`).join("")}</div>`);
}
function chooseDream(slot){
  state.dreamSlot=slot;
  showModal("Choose a piece",`<div class="outfit-grid">${garments.map((g,id)=>g.slot===slot?`<button class="product" ${attr("dream-pick",id)}>${garmentArt(g)}<h3>${esc(g.name)}</h3></button>`:"").join("")}</div>${textButton("Back to Dream Outfit","dream",undefined,"back")}`);
}
function compare(){
  const other=state.outfit.alternative?[0,1,2,3]:[4,1,2,3];
  const otherIndex=state.outfit.alternative?0:1;
  if(!other.every(i=>state.items.includes(i))){showModal("No other outfit available",`<p>Your current outfit is still here.</p>${button("Keep current outfit","close")}`);return;}
  showModal("Compare alternatives",`<p>Compare the pieces in the current outfit with one other example outfit.</p><div class="two"><div><h3>Current outfit</h3>${pieces(state.outfit.ids,"outfit")}</div><div><h3>Alternative</h3>${pieces(other,"outfit")}</div></div><div class="actions">${button("Choose alternative","alternative-pick",otherIndex)}${button("Keep current outfit","close",undefined,"secondary")}</div>`);
}
function swap(){
  showModal("Swap a piece",`<p>Choose the slot you’d like to change.</p><div class="rowlist">${state.outfit.ids.map((id,i)=>row(esc(garments[id].name),garments[id].category,"swap-slot",i,"swap")).join("")}</div>`);
}
function swapOptions(slot){
  state.swapSlot=slot;
  const id=state.outfit.ids[slot], current=garments[id];
  const options=garments.map((g,i)=>({g,i})).filter(({g,i})=>i!==id&&g.slot===current.slot&&state.items.includes(i));
  showModal("Choose a replacement",`<p>Replacing ${esc(current.name)}. The other pieces will stay in place.</p>
  ${options.length?`<div class="outfit-grid">${options.map(({g,i})=>`<button type="button" class="product" ${attr("swap-pick",i)}>${garmentArt(g)}<h3>${esc(g.name)}</h3><p>Select replacement</p></button>`).join("")}</div>`:"<p>No eligible alternatives for this slot in the example wardrobe.</p>"}${textButton("Keep current piece","close")}`);
}
function profileEdit(){
  showModal("Edit your style profile",`<form id="profile-form" class="form"><label>Name<input name="name" maxlength="55" required value="${esc(state.profile.name)}"></label>
  <label>Occasion <small>Clear the field to remove this preference</small><input name="occasion" maxlength="40" value="${esc(state.profile.occasion)}"></label>
  <label>Colors <small>Optional</small><input name="colors" maxlength="40" value="${esc(state.profile.colors)}"></label>
  <label>Style goal <small>Optional</small><input name="goal" maxlength="90" value="${esc(state.profile.goal)}"></label>
  <button class="btn primary" type="submit">Save profile</button></form>`);
}
const previewCopy={
 "Outfit Scan":"Choose a photo after reviewing consent. This offline preview does not upload images or generate analysis.",
 "Hairstyle":"Review supported attributes where available. A photo can produce limited or unknown observations.",
 "Grooming":"Existing beard and grooming flows offer task-specific manual or photo inputs where supported.",
 "Appearance":"Review current appearance in Profile. Photo-based estimates do not replace confirmed information.",
 "Analysis history":"Previous owner-scoped runs would appear here with original evidence and limitations.",
 "Try-on":"Provider availability cannot be checked offline. Production checks provider capabilities before requesting a photo.",
 "Garment extraction":"Photo selection and consent precede candidate review. Add checked pieces explicitly, or use manual entry.",
 "Wear history":"Owner wear records and supported wardrobe insights appear here when available.",
 "Lifestyle and constraints":"Review existing fields such as goals, routines and constraints. Stored values affect only the tasks that use them.",
 "Learning and privacy":"Review existing consent, suggestions and information controls. Example selections are not applied to an account.",
 "Account and settings":"Existing surfaces include account settings, support and subscription. This prototype does not manage billing or account data.",
 "Optional onboarding":"You can explore as a guest, use supported manual selections or choose a photo after consent. A photo is optional."
};

let nextSavedKey=1;
const scopeData={};
let activeScope="owner";
const scopeFor=mode=>["guest","returning"].includes(mode)?"guest":mode==="empty"?"empty-owner":"owner";
function switchScope(mode){
  const next=scopeFor(mode);
  if(next===activeScope)return;
  scopeData[activeScope]={items:state.items, profile:state.profile, draft:state.draft, saved:state.saved};
  const record=scopeData[next]||{
    items:next==="empty-owner"?[]:Array.from({length:6},(_,i)=>i),
    profile:next==="guest"?{name:"Guest",occasion:"",colors:"",goal:""}:{...styleProfile},
    draft:blank(),saved:[]
  };
  Object.assign(state,record,{filter:"All pieces",search:"",outfit:structuredClone(example),archive:null});
  activeScope=next;
}
const handlers={
 go(value){closeModal();navigate(value);},
 close(){closeModal();},
 scenarios(){
   const states=[["today","Owner · Today’s Look"],["owner","Owner · Wardrobe available"],["empty","Owner · Empty wardrobe"],["incomplete","Owner · Incomplete preferences"],["guest","First-time guest"],["returning","Returning guest"]];
   showModal("Preview scenarios",`<p>These scenarios only change the offline demo.</p><div class="rowlist">${states.map(([v,l])=>row(l,"","scenario",v)).join("")}${row("First application launch","","go","entry")}</div>`);
 },
 scenario(value){switchScope(value);state.home=value;state.guest=["guest","returning"].includes(value);closeModal();navigate("home");},
 "start-guest"(){handlers.scenario("guest");},
 auth(value){showModal(value==="register"?"Create an account":"Sign in",`<p>This prototype does not collect credentials. You can switch to the example owner to review the intended return.</p>${button("Continue as example owner","owner-return")}${textButton("Cancel","close")}`);},
 "owner-return"(){switchScope("owner");state.guest=false;state.home="owner";closeModal();navigate(state.returnTo||"home");state.returnTo=null;announce("Example owner selected. Review the action before continuing.");},
 ask(){showModal("Ask Stylist",`<p>Ask about an occasion, a garment or how to put a look together. Live replies are unavailable offline.</p>${button("Build an outfit","start")}`);},
 preview(value){showModal(esc(value),`<p>${previewCopy[value]||"This surface remains available through its existing app route."}</p>${value==="Appearance"?button("Review profile","go","profile","secondary"):value==="Garment extraction"?button("Add manually","add"):textButton("Close","close")}`);},
 today(){showModal(state.home==="today"?"Today’s Look · example":"City layers",`<div class="frame story-preview">${image("wp1_city_layers_v1_768.webp","Editorial city layers example")}</div>${weatherBadge()}<div class="panel"><h3>Why this outfit suits you</h3><p>In this example, the light jacket adds a layer for 19°C, while the shirt and tailored trousers align with Avery’s sample Office preference.</p><p class="small">Illustrative styling rationale and weather.</p></div><div class="actions">${button("Try on","preview","Try-on")}${button("View outfit pieces","go","result","secondary")}</div>`);},
 "date-plan"(){showModal("Plan a date look",`<p>Start a Date outfit from your wardrobe. Add the evening weather if you want an extra layer to consider.</p><div class="actions">${button("Plan a date outfit","date-build")}${button("Include evening weather","date-build","weather","secondary")}</div>`);},
 "date-build"(value){state.draft.event=false;state.draft.occasion="Date";state.draft.weather=value==="weather"?demoWeather.dateHint:"";closeModal();navigate("builder");},
 "weather-build"(){state.draft.weather=`${demoWeather.temperature} · ${demoWeather.condition}`;closeModal();navigate("builder");},
 event(){showModal("Friday dinner",`<p>18 December · Example owner event. Date is a supported prefill you can review in Outfit Builder.</p>${button("Plan an outfit","event-build")}`);},
 "event-build"(){state.draft.event=true;state.draft.occasion="Date";closeModal();navigate("builder");},
 start(){closeModal();navigate("builder");},
 discover(value){state.discover=value;state.query="";paintAction();},
 "discover-clear"(){state.query="";paintAction();},
 story(value){const s=stories[Number(value)];showModal(s.title,`<div class="frame story-preview">${image(s.image,s.title)}</div><p>${s.desc}</p><p class="small">Editorial inspiration</p>`);},
 "discover-filter"(){showModal("Discover filters",`<p>Browse by content type or apply an INR budget.</p><div class="actions">${button("Shop the edit","select-discovery","For You","secondary")}${button("Complete Looks","select-discovery","Complete Looks","secondary")}${button("Budget","budget")}</div>`);},
 "select-discovery"(value){closeModal();handlers.discover(value);},
 budget(){showModal("Budget Discovery",`<form id="budget-form" class="form">${selectField("scope","Budget scope",["Item cap","Outfit subtotal cap"],state.budgetScope)}
   <label>Maximum in INR<input name="cap" type="number" min="1" step="1" value="${state.budget??""}" required placeholder="350"></label><p>Only comparable source prices qualify. Owned pieces are outside the catalog acquisition subtotal.</p><div class="actions"><button class="btn primary" type="submit">Apply cap</button>${button("Reset","budget-reset",undefined,"secondary")}</div></form>`);},
 "budget-reset"(){state.budget=null;closeModal();render();announce("Budget filter cleared.");},
 offer(value){const item=catalog[Number(value??0)]||catalog[0];showModal(`${item.name} · catalog example`,`<div class="frame story-preview">${image(item.image,item.name)}</div><p>${item.price===null?"Price unavailable in this fixture. This item does not qualify for an INR cap.":"Example listed offer: ₹350 INR. An offer with unknown currency does not qualify for the cap."}</p><p>Retailer stock and checkout are unavailable offline.</p>`);},
 battle, "battle-answer"(value){state.answer=value;battle();announce(`${value} selected.`);},
 dream, "dream-slot"(value){chooseDream(Number(value));},
 "dream-pick"(value){state.dream[state.dreamSlot]=Number(value);dream();announce("Dream Outfit updated.");},
 filter(value){state.filter=value;paintAction();},
 "filter-clear"(){state.filter="All pieces";state.search="";paintAction();},
 sort(){showModal("Sort wardrobe",`<div class="rowlist">${["Added order","Name A–Z"].map(v=>row(v,state.sort===v?"Selected":"","sort-pick",v)).join("")}</div>`);},
 "sort-pick"(value){state.sort=value;closeModal();render(true);},
 garment(value){garmentDialog(Number(value));},
 add(){garmentForm();}, "photo-add"(){garmentForm(null,true);}, "edit-garment"(value){garmentForm(Number(value));},
 preferred(value){state.draft.preferred=Number(value);closeModal();navigate("builder");},
 wear(value){showModal("Log a wear",`<p>Confirm a wear entry for ${esc(garments[Number(value)].name)} in this example.</p>${button("Confirm wear","wear-confirm",value)}`);},
 "wear-confirm"(){closeModal();announce("Example wear recorded for this interaction.");},
 remove(value){showModal("Remove this garment?",`<p>This removes the piece from the prototype wardrobe.</p>${button("Remove garment","remove-confirm",value,"secondary")}${textButton("Cancel","close")}`);},
 "remove-confirm"(value){state.items=state.items.filter(id=>id!==Number(value));closeModal();render(true);announce("Garment removed from this demo.");},
 alternatives:compare,
 "alternative-pick"(value){
   state.outfit.alternative=Number(value);state.outfit.ids=Number(value)?[4,1,2,3]:[0,1,2,3];closeModal();render(true);announce("Alternative selected.");
 },
 swap,"swap-slot"(value){swapOptions(Number(value));},
 "swap-pick"(value){state.outfit.ids[state.swapSlot]=Number(value);closeModal();render(true);announce("Piece swapped. Other pieces are unchanged.");},
 save(){
   if(state.guest){state.returnTo="result";showModal("Sign in to save this outfit",`<p>Saving uses an owner library. You can still explore as a guest.</p>${button("Preview sign-in","auth","sign-in")}${textButton("Cancel","close")}`);return;}
   if(state.saved.some(s=>signature(s)===signature(state.outfit)))return;
   state.saved.unshift({...structuredClone(state.outfit),key:nextSavedKey++});render(true);announce("Illustrative outfit saved for this session.");
 },
 "open-saved"(value){state.archive=Number(value);navigate("archive");},
 "remove-saved"(value){
   showModal("Remove this saved look?",`<p>The original garment examples remain in your wardrobe.</p>${button("Remove saved look","remove-saved-confirm",value,"secondary")}${textButton("Cancel","close")}`);
 },
 "remove-saved-confirm"(value){state.saved=state.saved.filter(s=>s.key!==Number(value));closeModal();navigate("saved");announce("Example saved look removed.");},
 "profile-edit":profileEdit,
 appearance(){showModal("Current appearance",`<div class="panel"><strong>Hair color · Confirmed</strong><p>Dark brown · illustrative profile information</p></div><div class="panel"><strong>Face shape · Unknown</strong><p>No supported observation is available.</p></div><p>Photo acceptance, estimated attributes and current confirmed information are distinct.</p>${textButton("Review preferences","profile-edit")}`);}
};

function closeModal(){if(dialog.open)dialog.close();}
function paintAction(){
  const el=document.activeElement, action=el?.dataset.action, value=el?.dataset.value;
  render();
  if(action){
    const next=[...main.querySelectorAll("[data-action]")].find(n=>n.dataset.action===action&&n.dataset.value===value);
    next?.focus({preventScroll:true});
  }
}
document.addEventListener("click",event=>{
  const control=event.target.closest("[data-action]");
  if(!control)return;
  handlers[control.dataset.action]?.(control.dataset.value);
});
document.addEventListener("input",event=>{
  const ctrl=event.target;
  if(ctrl.form?.id!=="builder-form")return;
  state.draft[ctrl.name]=ctrl.value;
  ctrl.form.querySelector("button[type=submit]").disabled=!(state.draft.query.trim()||Object.keys(choices).every(k=>state.draft[k]));
  document.getElementById("fallback").innerHTML=fallback();
});
document.addEventListener("change",event=>{
  const ctrl=event.target;
  if(ctrl.form?.id==="add-form"&&ctrl.name==="photo"){
    const file=ctrl.files[0], preview=document.getElementById("garment-photo-preview");
    document.getElementById("photo-error").textContent=file&&(!file.type.startsWith("image/")||file.size>8000000)?"Choose an image up to 8 MB.":"";
    if(preview.src.startsWith("blob:"))URL.revokeObjectURL(preview.src);
    preview.removeAttribute("src");preview.hidden=true;
    if(file&&file.type.startsWith("image/")&&file.size<=8000000){preview.src=URL.createObjectURL(file);preview.hidden=false;}
  }
  if(ctrl.form?.id==="add-form"&&ctrl.name==="category"&&typesByCategory[ctrl.value])ctrl.form.elements.type.innerHTML=selectGarmentType(ctrl.value);
});
const submits={
 "discover-search"(form){state.query=form.search.trim();render(true);},
 "wardrobe-search"(form){state.search=form.search.trim();render(true);},
 "budget-form"(form){
   if(!["Item cap","Outfit subtotal cap"].includes(form.scope))return;
   state.budget=Number(form.cap);state.budgetScope=form.scope;
   closeModal();handlers.discover(form.scope==="Item cap"?"For You":"Complete Looks");announce(`INR cap applied: ₹${state.budget}.`);
 },
 "builder-form"(){
   if(state.guest){
     state.returnTo="builder";
     showModal("Sign in to build an outfit",`<p>Building uses an owner wardrobe. The guest collection remains separate.</p>${button("Preview sign-in","auth","sign-in")}${textButton("Cancel","close")}`);return;
   }
   if(!state.draft.query.trim()&&!Object.keys(choices).every(k=>state.draft[k]))return;
   const request=Object.fromEntries(Object.keys(choices).map(k=>[k,state.draft[k]||defaults[k]]));
   const ids=[0,1,2,3].map(slot=>{
     const pref=state.draft.preferred;
     if(pref!==null&&state.items.includes(pref)&&garments[pref].slot===slot)return pref;
     return state.items.find(id=>garments[id].slot===slot);
   });
   if(ids.some(id=>id===undefined)){
     showModal("No complete outfit available",`<p>Add eligible pieces or edit your request. This fixture has no partial outfit.</p>${button("Open Wardrobe","go","wardrobe")}${textButton("Edit request","close")}`);return;
   }
   state.outfit={ids,request:{...request,weather:state.draft.weather},alternative:0};navigate("result");
 },
 "add-form"(form){
   const {category,type,color,material,photo}=form;
   const preview=document.getElementById("garment-photo-preview");
   if(photo?.size&&preview.hidden)return;
   const photoUrl=preview.hidden?null:preview.src;
   if(!typesByCategory[category]?.includes(type)||!colors.includes(color))return;
   const existing=state.editing===null?null:garments[state.editing];
   const g={category,type,name:existing?.name||`${color} ${type.toLowerCase()}`,color,material:material.trim(),slot:Object.keys(typesByCategory).indexOf(category),art:existing?.art??null,photo:photoUrl||existing?.photo||null};
   if(existing){
     const oldId=state.editing,newId=garments.length;
     state.items=state.items.map(id=>id===oldId?newId:id);
     if(state.draft.preferred===oldId)state.draft.preferred=newId;
   }else state.items.push(garments.length);
   garments.push(g);
   closeModal();state.filter="All pieces";state.search="";
   if(state.page==="wardrobe")render(true);else navigate("wardrobe");
   announce("Garment saved in this prototype.");
 },
 "profile-form"(form){
   const name=form.name.trim();
   if(!name)return;
   state.profile={name,occasion:form.occasion.trim(),colors:form.colors.trim(),goal:form.goal.trim()};
   closeModal();render(true);announce("Example profile updated.");
 }
};
document.addEventListener("submit",event=>{
  const submit=submits[event.target.id];
  if(!submit)return;
  event.preventDefault();
  submit(Object.fromEntries(new FormData(event.target)));
});
function syncRoute(){
  closeModal();
  const page=location.hash.slice(1);
  state.page=[...codes,"builder","result","saved","archive","entry","system"].includes(page)?page:"home";
  render(true);window.scrollTo(0,0);
}
main.dataset.screen=state.page;
window.addEventListener("hashchange",syncRoute);
syncRoute();
