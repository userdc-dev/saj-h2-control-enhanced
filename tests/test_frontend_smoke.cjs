/* Minimal, dependency-free dynamic card smoke test in Node.
 * Exercises actual card methods and interaction handlers without HA/inverter,
 * a real browser, or remote network calls. Not a replacement for browser QA.
 */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

class MockNode {
  constructor(tag){
    this.tagName=tag.toLowerCase();
    this.children=[];
    this.parentElement=null;
    this.attributes={};
    this.listeners={};
    this.style={};
    this.className="";
    this.value="";
    this.open=false;
    this.disabled=false;
    this.tabIndex=-1;
    this._text="";
  }
  set textContent(v){this._text=String(v);this.children=[];}
  get textContent(){return this._text+this.children.map(c=>c.textContent||"").join("");}
  append(...items){
    for(const item of items){
      const child=typeof item==="string"?new MockNode("text"):item;
      if(typeof item==="string")child._text=item;
      child.parentElement=this;
      this.children.push(child);
    }
  }
  replaceChildren(...items){this._text="";this.children=[];this.append(...items);}
  replaceWith(...items){
    if(!this.parentElement)return;
    const siblings=this.parentElement.children;
    const index=siblings.indexOf(this);
    if(index<0)return;
    for(const item of items)item.parentElement=this.parentElement;
    siblings.splice(index,1,...items);
    this.parentElement=null;
  }
  setAttribute(name,value){this.attributes[name]=String(value);if(name==="class")this.className=String(value);}
  getAttribute(name){return this.attributes[name]??null;}
  addEventListener(type,callback){this.listeners[type]=callback;}
  querySelector(selector){
    const selectorMatch=node=>selector==="input"?node.tagName==="input":
      selector.startsWith(".")?node.className.split(" ").includes(selector.slice(1)):
      node.tagName===selector;
    for(const node of this.walk())if(selectorMatch(node))return node;
    return null;
  }
  *walk(){for(const n of this.children){yield n;yield* n.walk();}}
  getBoundingClientRect(){return {left:0,width:920,height:300};}
  select(){this._selectedText=this.value;}
  focus(){}
}
class MockHTMLElement extends MockNode {
  constructor(){super("custom-card");}
  attachShadow(){this.shadowRoot=new MockNode("shadow-root");return this.shadowRoot;}
}
const registry=new Map();
const copied=[];
const globals={
  document:{
    createElement:tag=>new MockNode(tag),
    createElementNS:(_ns,tag)=>new MockNode(tag),
    execCommand:()=>true
  },
  customElements:{get:name=>registry.get(name),define:(name,ctor)=>registry.set(name,ctor)},
  window:{customCards:[],confirm:()=>true},
  navigator:{clipboard:{writeText:async value=>{copied.push(value);}}},
  HTMLElement:MockHTMLElement,
  Intl,Date,Promise,Math,Map,Set,Number,Object,String,JSON,
  console,
};
const js=fs.readFileSync(path.resolve(__dirname,"../custom_components/saj_h2_control_enhanced/frontend/saj-tou-dynamic-card.js"),"utf8");
vm.runInNewContext(js,globals,{filename:"saj-tou-dynamic-card.js"});
const Card=registry.get("saj-tou-dynamic-card");
assert.ok(Card,"custom element registered");
const build=JSON.parse(fs.readFileSync(path.resolve(__dirname,
  "../custom_components/saj_h2_control_enhanced/manifest.json"),"utf8")).version;
const Current=registry.get("saj-h2-control-v"+build.replaceAll(".",""));
assert.ok(Current&&Card.prototype instanceof Current,"old and new card names both resolve on clean load");
const card=new Current();
const roles=[
  ["grid_signed_power","sensor.home_grid_signed_power","Grid power signed"],
  ["grid_import_power","sensor.home_grid_import_power","Power imported"],
  ["grid_export_power","sensor.home_grid_export_power","Power exported"],
  ["battery_charged_energy","sensor.home_battery_energy_charged","Energy charged"],
  ["battery_discharged_energy","sensor.home_battery_energy_discharged","Energy discharged"],
  ["battery_state_of_charge","sensor.home_battery_soc","Battery state of charge"],
  ["solar_production_energy","sensor.home_solar_kwh","Solar total"],
  ["solar_production_power","sensor.home_solar_w","Solar watts"],
  ["grid_import_energy_estimate","sensor.home_import_kwh","Grid import energy"],
  ["grid_export_energy_estimate","sensor.home_export_kwh","Grid export energy"]
];
const states={};
for(const [role,id,name] of roles){
  states[id]={entity_id:id,state:"1",attributes:{friendly_name:name,saj_energy_role:role}};
}
const forecastId="sensor.owner_editable_solar_forecast";
states[forecastId]={
  entity_id:forecastId,state:"75",last_updated:new Date().toISOString(),
  attributes:{
    friendly_name:"Editable solar forecast",saj_tou_role:"editable_forecast",
    today:75,remaining_today:35,tomorrow:80,week:500,
    daily:Array.from({length:7},(_,i)=>({
      date:new Date(Date.now()+i*86400000).toISOString().slice(0,10),
      kwh:75+i,
    })),
    hourly_today:Array.from({length:24},(_,i)=>({
      hour:String(i).padStart(2,"0")+":00",kwh:i>6&&i<19?4:0,cloud:25
    })),
    settings:{
      configured:true,
      groups:[{count:9,watts:440,azimuth:29,tilt:25},
              {count:15,watts:440,azimuth:27,tilt:25},
              {count:6,watts:440,azimuth:299,tilt:25}],
      efficiency:87,ac_limit_kw:10
    },learning:{status:"Calibrating",clear_sky_hours:2}
  }
};
states["sensor.owner_cost_estimate"]={
  entity_id:"sensor.owner_cost_estimate",state:"1.51",
  attributes:{
    saj_tou_role:"cost_estimate",
    pricing:{
      configured:true,currency:"AUD",
      tariff_profile:{
        configured:true,version:1,import_bands:[],
        default_import_rate:.35,export_standard_rate:.05,export_fallback_rate:.05,
        export_high_rate:.3,export_high_windows:[],export_standard_windows:[],
        daily_supply:1.5,gst_percent:10,gst_mode:"included",
        gst_on_import:true,gst_on_export:false,gst_on_supply:true,
        other_tax_percent:0,other_tax_on_import:true,other_tax_on_export:false,
        other_tax_on_supply:true,high_fit_eligibility:"battery_only_unverified"
      }
    },
    today:{net_cost:1.51,import_kwh:.03,export_kwh:.2,
           import_cost:.01,export_credit:.01,supply_cost:1.5,
           supply_days_charged:1,coverage_seconds:3600,tariff_coverage_seconds:3600,
           self_supply_estimated_benefit:0.4,battery_discharge_illustrative_value:0.3,
           import_bands:[],export_bands:[]},
    month:{net_cost:1.51,import_kwh:.03,export_kwh:.2,
           import_cost:.01,export_credit:.01,supply_cost:1.5,
           supply_days_charged:1,coverage_seconds:3600,tariff_coverage_seconds:3600,
           self_supply_estimated_benefit:0.4,battery_discharge_illustrative_value:0.3,
           import_bands:[],export_bands:[]}
  }
};
// Daily read-only inverter kWh counters are not power (W) and should
// remain separate from the gap-aware derived grid import/export totals.
for(const [key,value] of Object.entries({
  solar_today:15.26,home_today:4.86,
  battery_charge_today:9.86,battery_discharge_today:0.42
})){
  const id="sensor.saj_h2_safe_monitor_"+key;
  states[id]={entity_id:id,state:String(value),
    attributes:{friendly_name:"SAJ H2 Safe Monitor "+key,
                unit_of_measurement:"kWh"}};
}
for(const [key,value] of Object.entries({
  solar:12410,home:2980,battery:-9440,soc:99,
  stored:39.60,gridImport:0,gridExport:0,
  outlook:78.36,remaining:15.32,tomorrow:94.34
})){
  const ids={
    solar:"total_solar_power",
    home:"home_consumption",
    battery:"battery_power",soc:"battery_state_of_charge",
    stored:"estimated_battery_energy",
    gridImport:"grid_import_direction_unverified",
    gridExport:"grid_export_direction_unverified",
    outlook:"today_s_solar_outlook_actual_remaining",
    remaining:"solar_forecast_remaining_today",
    tomorrow:"tomorrow_s_solar_forecast"
  };
  const id="sensor.saj_h2_safe_monitor_"+ids[key];
  states[id]={entity_id:id,state:String(value),attributes:{}};
}
card._hass={states,config:{currency:"AUD"},callApi:async()=>[]};

const find=(root,className)=>[root,...root.walk()]
  .find(n=>n.className.split(" ").includes(className));
const findAll=(root,tag)=>[root,...root.walk()].filter(n=>n.tagName===tag);

async function main(){
  // Draft persistence and recovery must never apply settings or rebase silently.
  const stored=new Map();
  globals.window.sessionStorage={getItem:key=>stored.get(key)||null,
    setItem:(key,value)=>stored.set(key,value),removeItem:key=>stored.delete(key)};
  const editor=()=>{
    const result=new Current();result._page="control";
    result._hass={user:{id:"recovery-user"},states:{},config:{time_zone:"Australia/Adelaide"},
      callWS:()=>{throw Error("Draft recovery must not invoke a service");}};
    return result;
  };
  const group={id:"recovery-device",entities:{
    charge_schedules:{state:"0",attributes:{schedules:[]}},
    discharge_schedules:{state:"0",attributes:{schedules:[]}},
    sync_status:{state:"Verified",attributes:{vpp_action:{status:"idle"}}}
  }};
  const first=editor(),draft=first._draftFor(group);
  draft.changed=true;draft.charge.push({slotNumber:1,start:"23:55",end:"00:10",percent:50,days:["Mon"]});
  first._storeDraft(group.id,draft);
  const restoredEditor=editor(),restored=restoredEditor._draftFor(group);
  assert.equal(restored.changed,true);assert.equal(restored.recovered,true);
  assert.equal(restored.charge[0].start,"23:55");
  assert.match(restoredEditor.scheduleSection(group,"charge",restored).textContent,/Split overnight/);
  const anotherUser=editor();anotherUser._hass.user.id="different-user";
  assert.equal(anotherUser._draftFor(group).changed,false,"drafts must be scoped to the signed-in HA user");
  assert.equal(editor()._draftFor({...group,id:"another-device"}).changed,false);
  group.entities.sync_status.attributes.vpp_action={status:"running"};
  const deferredEditor=editor();assert.equal(deferredEditor._draftFor(group).changed,false);
  group.entities.sync_status.attributes.vpp_action={status:"completed"};
  assert.equal(deferredEditor._draftFor(group).recovered,true,"recovery waits until temporary settings are released");
  group.entities.charge_schedules.attributes.schedules=[{slot:2,start:"09:00",end:"09:30",weekday_mask_raw:2,power_percent_raw:50}];
  assert.equal(restoredEditor._draftConflicts(group,restored),true);
  assert.equal(restored.baselineCharge.length,0,"foreign changes must not silently replace the expected baseline");
  restored.charge[0].start="08:00";restored.charge[0].end="08:30";
  restored.discharge=[{slotNumber:1,start:"08:10",end:"08:40",percent:50,days:["Mon"]}];
  assert.match(restoredEditor.scheduleSection(group,"charge",restored).textContent,/Overlaps discharging schedule 1/);
  await restoredEditor._saveSchedules(group);
  assert.match(restoredEditor._scheduleWriteFeedback,/Fix the schedule warnings/);
  restored.discharge=[];restored.charge[0].days=[];
  assert.match(restoredEditor.scheduleSection(group,"charge",restored).textContent,/Choose at least one weekday/);
  const key=first._draftStorageKey(group.id);
  stored.set(key,"{invalid JSON");assert.equal(editor()._draftFor(group).changed,false);
  assert.equal(stored.has(key),false);
  globals.window.sessionStorage.setItem=()=>{throw Error("Storage blocked");};
  first._storeDraft(group.id,draft);assert.equal(first._draftStorageError,true);assert.equal(draft.changed,true);
  const clockState={status:"scheduled",start_local:"2026-12-26T14:00:00Z",end_local:"2026-12-26T14:05:00Z",
    active_utc:"2026-12-26T14:00:20Z",cleanup_utc:"2026-12-26T14:05:20Z"};
  assert.match(first._countdownText(clockState,Date.parse("2026-12-26T14:00:00Z")),/Starts in 20 sec/);
  assert.match(first._countdownText(clockState,Date.parse("2026-12-26T14:05:00Z")),/Window ends in 20 sec/);
  assert.match(first._countdownText(clockState,Date.parse("2026-12-26T14:05:21Z")),/Waiting for restoration confirmation/);
  assert.match(first._countdownText({...clockState,status:"review"}),/Check needed/);
  assert.match(first._lastAction({...clockState,status:"completed",direction:"discharge",exact_restoration:true}).textContent,/fully restored and verified/);
  assert.match(first._lastAction({...clockState,status:"stopped_with_changes",direction:"discharge",external_changes_preserved:true}).textContent,/not a full restore/);
  delete globals.window.sessionStorage;
  console.log("Control reliability: scoped draft recovery, foreign changes, no service calls, inline warnings and honest countdown/results OK");
  const guide=card._energySetupGuide();
  assert.equal(guide.tagName,"details");
  assert.equal(guide.open,false,"sensor guide must start collapsed");
  assert.equal(findAll(guide,"section").length,4,"4 compact sensor groups");
  assert.ok(guide.textContent.includes("Energy charged"));
  assert.ok(guide.textContent.includes("Energy discharged"));
  assert.ok(guide.textContent.includes("Grid · Electricity"));
  const inputs=findAll(guide,"input");
  assert.ok(inputs.some(input=>input.value==="sensor.home_battery_energy_charged"));
  assert.ok(inputs.some(input=>input.value==="sensor.home_battery_energy_discharged"));
  const row=inputs.find(input=>input.value==="sensor.home_grid_signed_power").parentElement;
  const copyButton=row.children.find(node=>node.tagName==="button");
  assert.ok(copyButton&&!copyButton.disabled,"copy button enabled for discovered ID");
  copyButton.listeners.click();
  await Promise.resolve();
  assert.deepEqual(copied,["sensor.home_grid_signed_power"]);
  row.children[0].listeners.click();
  assert.equal(row.children[0]._selectedText,"sensor.home_grid_signed_power");

  const originalHistoryChart=card._historyChart.bind(card);
  card._historyChart=()=>new MockNode("div");
  const energy=card._energyOverview();
  const live=find(energy,"livePowerFlow");
  assert.ok(live,"live power flow is present");
  assert.ok(live.textContent.includes("12.41 kW"));
  assert.ok(live.textContent.includes("9.44 kW"));
  assert.ok(live.textContent.includes("Charging"));
  assert.ok(live.textContent.includes("Battery · 99%"));
  const labels=findAll(live,"text");
  assert.equal(labels.find(n=>n.textContent==="Grid").getAttribute("x"),"74");
  assert.equal(labels.find(n=>n.textContent==="Home").getAttribute("x"),"386");
  const moving=root=>findAll(root,"path").filter(n=>n.className==="sajFlowMoving");
  assert.equal(moving(live).length,3,"idle grid does not animate");
  const sample={solar:0,home:1500,battery:500,soc:50,gridImport:1000,gridExport:0};
  const importing=card._livePowerFlow(sample,{}, {});
  assert.ok(importing.textContent.includes("Import*"));
  assert.ok(importing.textContent.includes("Discharging"));
  assert.equal(moving(importing).find(n=>n.getAttribute("d")==="M230 232 V298").style.animationDirection,"reverse");
  const exporting=card._livePowerFlow({...sample,gridImport:0,gridExport:500},{},{});
  assert.equal(moving(exporting).find(n=>n.getAttribute("d")==="M144 210 H208").style.animationDirection,"reverse");
  const missing=card._livePowerFlow({solar:null,home:null,battery:null,soc:null,gridImport:null,gridExport:null},{},{});
  assert.equal(moving(missing).length,0);
  assert.ok(missing.textContent.includes("Unavailable"));
  assert.ok(!find(energy,"flowTable"),"duplicate table removed");
  for(const label of ["Generated today: 15.26 kWh","Used today: 4.86 kWh","Charged: 9.86 kWh","Discharged: 0.42 kWh","Imported: 0.03 kWh","Exported: 0.20 kWh"])
    assert.ok(live.textContent.includes(label),label);
  const tiles=findAll(energy,"button").filter(n=>n.className==="forecastStat");
  assert.equal(tiles.length,4);
  assert.ok(find(energy,"energyVisualGrid"));
  assert.ok(find(energy,"energyForecastPanel"));
  assert.ok(tiles[0].textContent.includes("40.00 kWh"));
  const originalPeriod=card._forecastPeriod;
  const originalGo=card._goPage;
  let page;
  card._goPage=p=>{page=p;};
  for(const [i,period] of ["Today","Remaining today","Today","Tomorrow"].entries()){
    tiles[i].listeners.click();
    assert.equal(page,"forecast");
    assert.equal(card._forecastPeriod,period);
  }
  card._goPage=originalGo;
  card._forecastPeriod=originalPeriod;
  assert.ok(energy.textContent.includes("0 W"));
  delete states["sensor.saj_h2_safe_monitor_battery_discharge_today"];
  const absent=card._energyOverview();
  assert.ok(find(absent,"livePowerFlow").textContent.includes("Discharged: —"),
    "missing energy sensor must not be silently shown as zero");
  states["sensor.saj_h2_safe_monitor_battery_discharge_today"]={
    entity_id:"sensor.saj_h2_safe_monitor_battery_discharge_today",
    state:"0.42",attributes:{unit_of_measurement:"kWh"}};
    card._historyChart=originalHistoryChart;
  card._historyPending=true;
  for(const data of [null,{}]){
    card._historyData=data;
    const empty=card._historyChart();
    assert.ok(empty.textContent.includes("v"+build));
    const toolbar=findAll(empty,"button").filter(b=>b.className==="historyZoomButton");
    assert.deepEqual(toolbar.map(b=>b.textContent),["+","−","Reset"]);
    assert.ok(toolbar.every(b=>b.disabled),"show disabled controls while readings unavailable");
  }
  card._historyPending=false;
  card._historyHours=1/6;
  card._historyData={
    solar:[{t:Date.now()-120000,y:3200},{t:Date.now()-60000,y:4200}],
    home:[{t:Date.now()-120000,y:1500},{t:Date.now()-60000,y:1100}],
    battery:[{t:Date.now()-120000,y:-800},{t:Date.now()-60000,y:-3000}],
    gridImport:[],gridExport:[]
  };
  const shortChart=card._historyChart();
  assert.ok(findAll(shortChart,"option").some(o=>o.textContent==="10 minutes"),
    "Historic Data dropdown offers a 10-minute window");
  assert.equal(findAll(shortChart,"option")[0].value,String(1/6),
    "shortest window comes before six hours");
  assert.ok(shortChart.textContent.includes("30-second steps"),
    "10-minute chart uses a precise 30-second hover cursor");
  assert.ok(find(shortChart,"historySvg").listeners.pointermove,
    "10-minute graph is mouse-hoverable");

  // Regression: exported power is negative on the purple graph even if
  // Recorder has NO matching event from the zero-valued import sensor.
  // Hover must display that exact export sample, not "no nearby reading".
  // The owner now opts into grid power; explicitly select it for these probes.
  card._historyVisible.grid=true;
  const hoverTarget=Math.round((Date.now()-65000)/30000)*30000;
  const makeSample=(w,t=hoverTarget)=>({t,y:w});
  const probeGrid=(imports,exports,offsetMs=0)=>{
    card._historyData={
      solar:[makeSample(9000)],home:[],battery:[],
      gridImport:imports,gridExport:exports
    };
    const rendered=card._historyChart();
    const plot=find(rendered,"historySvg");
    const hoverEpoch=hoverTarget+offsetMs;
    const fraction=(hoverEpoch-(Date.now()-600000))/600000;
    const svgX=63+fraction*(938-63);
    // SVG 960×360 in a 920×300 rectangle is letterboxed by 60px.
    // Hover must use the actual SVG coordinate transform, not rect.width/960.
    plot.listeners.pointermove({clientX:60+svgX*(300/360)});
    return {text:find(rendered,"historyTooltip").textContent,
      svg:plot};
  };
  const exportOnly=probeGrid([],[
    makeSample(6700,hoverTarget-85000),makeSample(6760)
  ]);
  assert.match(exportOnly.text,/Grid ±: -6\.76 kW · exporting/,
    "grid tooltip must show negative export when import has no nearby sample");
  assert.ok(exportOnly.text.includes("grid:")&&
    !exportOnly.text.includes("Grid ±: — no nearby reading"),
    "export-only reading must include the actual sample time");
  const importOnly=probeGrid([makeSample(3250)],[]);
  assert.match(importOnly.text,/Grid ±: 3\.25 kW · importing/,
    "grid tooltip must show positive import when export has no nearby sample");
  const combined=probeGrid([makeSample(1000)],[makeSample(2500)]);
  assert.match(combined.text,/Grid ±: -1\.50 kW · exporting/,
    "synchronous import and export readings should retain signed net flow");
  const idle=probeGrid([makeSample(0)],[]);
  assert.match(idle.text,/Grid ±: 0\.00 kW · no net exchange/,
    "a genuine zero must be distinguished from missing history");
  const asynchronous=probeGrid(
    [makeSample(2000,hoverTarget-20000)],
    [makeSample(6000,hoverTarget)]
  );
  assert.match(asynchronous.text,/Grid ±: -6\.00 kW · exporting/,
    "staggered nonzero sensors must not be subtracted as if simultaneous");
  const stale=probeGrid([], [makeSample(6300,hoverTarget-3*60000)]);
  assert.match(stale.text,/Grid ±: — no nearby reading/,
    "old grid sample outside the nearest-actual tolerance must remain missing");
  const absentGrid=probeGrid([],[]);
  assert.match(absentGrid.text,/Grid ±: — no nearby reading/,
    "only absent import AND export readings should yield a missing-value dash");

  // Regression for the owner's wide desktop screenshot: CSS max-height
  // letterboxes the 960x360 SVG, so rect-relative fractions misplace hover.
  card._historyHours=6;
  card._historyViewport=null;
  card._historyCursorEpoch=null;
  const chartNow=Date.now();
  card._historyData={
    solar:[{t:chartNow-5*3600000,y:12000},
           {t:chartNow-50*60000,y:3000}],
    home:[{t:chartNow-50*60000,y:900}],
    battery:[],gridImport:[],gridExport:[]
  };
  const chartWide=card._historyChart();
  card.shadowRoot.replaceChildren(chartWide);
  const wideSvg=find(card.shadowRoot,"historySvg");
  wideSvg.getBoundingClientRect=()=>({left:120,top:60,width:1500,height:390});
  const viewStart=Number(wideSvg.getAttribute("data-view-start"));
  const viewEnd=Number(wideSvg.getAttribute("data-view-end"));
  const desiredEpoch=viewStart+(viewEnd-viewStart)*0.85;
  const desiredSvgX=63+0.85*(938-63);
  const renderedScale=390/360;
  const wideLeftPad=(1500-960*renderedScale)/2;
  wideSvg.listeners.pointermove({
    clientX:120+wideLeftPad+desiredSvgX*renderedScale,clientY:200
  });
  const historyCursor=[...wideSvg.walk()].find(n=>
    n.tagName==="line"&&n.getAttribute("stroke-dasharray")==="4 4");
  assert.ok(historyCursor,"SVG includes the historic crosshair");
  assert.equal(historyCursor.getAttribute("visibility"),"visible");
  assert.ok(Math.abs(Number(historyCursor.getAttribute("x1"))-desiredSvgX)<2,
    "hover cursor must align with actual mouse coordinate under letterboxing");
  assert.ok(card._historyCursorEpoch>viewStart,
    "pointer maps into the real time domain");

  // getScreenCTM mapping must be preferred for transformed/zoomed displays.
  const transformedX=63+0.25*(938-63);
  wideSvg.getScreenCTM=()=>({inverse:()=>({})});
  wideSvg.createSVGPoint=()=>({
    x:0,y:0,matrixTransform(){return {x:(this.x-200)/2,y:0};}
  });
  wideSvg.listeners.pointermove({clientX:200+2*transformedX,clientY:80});
  assert.ok(Math.abs(Number(historyCursor.getAttribute("x1"))-transformedX)<2,
    "browser's SVG transformation handles nontrivial CSS display geometry");
  delete wideSvg.getScreenCTM;
  delete wideSvg.createSVGPoint;

  // Ctrl+wheel must zoom relative to the mouse, not the browser page.
  // A point near the right side excludes the early 12 kW peak on zoom.
  const highBefore=Number(wideSvg.getAttribute("data-y-high-kw"));
  assert.ok(highBefore>=12);
  let prevented=false;
  const cursorScreenX=120+wideLeftPad+desiredSvgX*renderedScale;
  wideSvg.listeners.wheel({ctrlKey:false,deltaY:-100,
    clientX:cursorScreenX,clientY:200,preventDefault(){prevented=true;}});
  assert.equal(prevented,false,"ordinary wheel scroll must be left alone");
  assert.equal(card._historyViewport,null,"ordinary wheel must not change zoom");
  wideSvg.listeners.wheel({ctrlKey:true,deltaY:-100,
    clientX:cursorScreenX,clientY:200,preventDefault(){prevented=true;}});
  assert.ok(prevented,"Ctrl+wheel prevents browser zoom only over chart");
  const zoomSvg=find(card.shadowRoot,"historySvg");
  const zoomStart=Number(zoomSvg.getAttribute("data-view-start"));
  const zoomEnd=Number(zoomSvg.getAttribute("data-view-end"));
  assert.ok(zoomEnd-zoomStart<viewEnd-viewStart,
    "Ctrl+wheel up must narrow the visible time range");
  assert.ok(Number(zoomSvg.getAttribute("data-y-high-kw"))<highBefore,
    "Y axis must rescale to the visible data and exclude old peaks");
  assert.ok(find(card.shadowRoot,"historyZoomHint").textContent.includes("Ctrl"));
  assert.ok(find(card.shadowRoot,"historySvg").listeners.pointerdown,
    "mobile users retain tap inspection");
  const zoomButtons=findAll(card.shadowRoot,"button").filter(b=>b.className==="historyZoomButton");
  assert.equal(zoomButtons.length,3,"zoom in/out/reset controls available on mobile");
  assert.equal(zoomButtons[0].disabled,false);
  assert.equal(zoomButtons[1].disabled,false);
  assert.equal(zoomButtons[2].disabled,false);
  zoomButtons[1].listeners.click();
  const afterZoomOutSvg=find(card.shadowRoot,"historySvg");
  const afterZoomOutSpan=Number(afterZoomOutSvg.getAttribute("data-view-end"))-
    Number(afterZoomOutSvg.getAttribute("data-view-start"));
  assert.ok(afterZoomOutSpan>zoomEnd-zoomStart,
    "mobile Zoom Out must increase the visible interval");
  const zoomInAgain=findAll(card.shadowRoot,"button")
    .find(b=>b.getAttribute("aria-label")==="Zoom in on historic graph");
  zoomInAgain.listeners.click();
  const afterZoomInSvg=find(card.shadowRoot,"historySvg");
  const afterZoomInSpan=Number(afterZoomInSvg.getAttribute("data-view-end"))-
    Number(afterZoomInSvg.getAttribute("data-view-start"));
  assert.ok(afterZoomInSpan<afterZoomOutSpan,
    "mobile Zoom In must narrow the interval");
  const resetButton=findAll(card.shadowRoot,"button")
    .find(b=>b.getAttribute("aria-label")==="Reset historic graph zoom");
  resetButton.listeners.click();
  const resetSvg=find(card.shadowRoot,"historySvg");
  assert.equal(card._historyViewport,null,"reset returns to full time window");
  assert.ok(Number(resetSvg.getAttribute("data-y-high-kw"))>=12,
    "reset restores original automatic kW axis");
  // Button zoom must retain the clicked time even after moving to the toolbar.
  const pos=f=>({clientX:120+wideLeftPad+(63+875*f)*renderedScale,pointerId:1,button:0,
    preventDefault(){}});
  const fraction=()=>[
    (Number(resetSvg.getAttribute("data-view-start"))-viewStart)/(viewEnd-viewStart),
    (Number(resetSvg.getAttribute("data-view-end"))-viewStart)/(viewEnd-viewStart)
  ];
  const checkView=(a,b)=>{
    const [left,right]=fraction();
    assert.ok(Math.abs(left-a)<.00001&&Math.abs(right-b)<.00001,
      "expected "+[a,b]+", saw "+[left,right]);
  };
  const events=resetSvg.listeners;
  for(const f of [.07,.93]){
    events.pointerdown(pos(f));events.pointerup(pos(f));
    events.pointermove(pos(.47));events.pointerleave();
    zoomInAgain.listeners.click();
    checkView(f/3,f/3+2/3);
    zoomInAgain.listeners.click();
    checkView(f*5/9,f*5/9+4/9);
    zoomButtons[1].listeners.click();
    checkView(f/3,f/3+2/3);
    resetButton.listeners.click();
    checkView(0,1);
  }
  events.pointerdown(pos(.91));events.pointermove(pos(.69));
  events.pointerup(pos(.69));checkView(.69,.91);
  const slide=find(card.shadowRoot,"historyWindow");
  slide.listeners.keydown({key:"ArrowLeft",preventDefault(){}});
  checkView(.668,.888);
  events.wheel({...pos(.3),deltaX:10000,deltaY:0});checkView(.78,1);
  events.dblclick(pos(.7));checkView(0,1);
  events.dblclick(pos(.01));checkView(0,.3);
  events.dblclick(pos(.1));checkView(0,1);
  events.pointerdown(pos(.1));events.pointermove(pos(.5));
  events.pointercancel(pos(.5));checkView(0,1);
  const touch=(f,id)=>({...pos(f),pointerId:id,pointerType:"touch"});
  events.pointerdown(touch(.6,1));events.pointerdown(touch(.8,2));
  events.pointermove(touch(.5,1));events.pointermove(touch(.9,2));
  events.pointerup(touch(.5,1));events.pointerup(touch(.9,2));
  checkView(.35,.85);
  events.pointerdown(touch(.4,1));events.pointermove(touch(.6,1));
  events.pointerup(touch(.6,1));checkView(.25,.75);
  events.keydown({key:"Escape",preventDefault(){}});checkView(0,1);
  console.log("History chart: off-centre zoom, range selection, pan, pinch and reset OK");
  // SOC has its own percentage scale, holds an unchanged reading across
  // the window, breaks at explicit unavailable events, and is independently
  // switchable along with every existing power series.
  const socNow=Date.now();
  card._historyHours=1/6;
  card._historyFetchedAt=socNow;
  card._historyViewport=null;
  card._historyAnchor=null;
  card._historyCursorEpoch=null;
  card._historyData={
    solar:[{t:socNow-540000,y:2000},{t:socNow-520000,y:2400}],
    home:[{t:socNow-540000,y:1200}], battery:[{t:socNow-540000,y:-800}],
    gridImport:[{t:socNow-540000,y:0}], gridExport:[{t:socNow-540000,y:1500}],
    soc:[{t:socNow-720000,y:92},{t:socNow-300000,y:null},
         {t:socNow-180000,y:90}]
  };
  const socChart=card._historyChart();
  card.shadowRoot.replaceChildren(socChart);
  const socSvg=find(socChart,"historySvg");
  const socPath=()=>findAll(find(card.shadowRoot,"historySvg"),"path")
    .find(p=>p.getAttribute("stroke")==="#f08cae");
  assert.ok(socPath(),"SOC must plot a held state even before the visible window");
  assert.equal((socPath().getAttribute("d").match(/M/g)||[]).length,2,
    "unavailable SOC must break the path rather than fabricate a continuous line");
  assert.ok(findAll(socSvg,"text").some(t=>t.textContent==="100%"));
  const kwHigh=Number(socSvg.getAttribute("data-y-high-kw"));
  assert.ok(kwHigh>=2.4&&kwHigh<10,"SOC must not inflate the kW axis");
  const inspectSoc=f=>socSvg.listeners.pointermove({clientX:60+(63+(908-63)*f)*300/360});
  inspectSoc(.2);
  assert.match(find(socChart,"historyTooltip").textContent,/Battery SOC: 92\.0%/);
  inspectSoc(.6);
  assert.match(find(socChart,"historyTooltip").textContent,/Battery SOC: — no nearby reading/);
  inspectSoc(.9);
  assert.match(find(socChart,"historyTooltip").textContent,/Battery SOC: 90\.0%/);
  for(const [key,label] of Object.entries({solar:"Solar production",home:"House usage",battery:"Battery ±",grid:"Grid ±",soc:"Battery SOC"})){
    const toggle=()=>findAll(find(card.shadowRoot,"historyLegend"),"label")
      .find(n=>n.textContent.includes(label));
    for(const checked of [false,true]){
      const input=findAll(toggle(),"input")[0];
      input.checked=checked; input.listeners.change();
      assert.equal(card._historyVisible[key],checked);
      assert.equal(findAll(toggle(),"input")[0].checked,checked);
      if(key==="soc")assert.equal(Boolean(socPath()),checked);
    }
  }
  console.log("History SOC: fixed percent axis, unchanged state, unavailable gap and all five toggles OK");
  card._historyFetchedAt=0;
  card._historyHours=24;
  card._historyViewport=null;
  card._historyCursorEpoch=null;
  card._historyData=null;
  // VPP preview is deliberately read-only. The "Return to
  // Self-consumption" button reuses an existing guarded mode-control path.
  const device={
    id:"saj-test-entry",
    entities:{
      operating_mode:{attributes:{
        raw_mode_code:1,last_verified_read:new Date().toISOString()
      }},
      outside_schedule:{attributes:{raw_fallback_code:1}},
      charge_count:{attributes:{slot_enable_mask:0}},
      discharge_count:{attributes:{slot_enable_mask:0}},
      charge_schedules:{state:"0",attributes:{schedules:[]}},
      discharge_schedules:{state:"0",attributes:{schedules:[]}},
      sync_status:{state:"Verified",attributes:{}}
    }
  };
  device.entities.sync_status.attributes.vpp_action={status:"idle"};
  const powerSource=states['sensor.owner_cost_estimate'];
  powerSource.attributes.saj_tou_entry_id=device.id;
  powerSource.attributes.live_battery={available:true,read_at:new Date().toISOString(),power_w:-3200,soc_percent:63};
  assert.match(card._vppLivePower(device).textContent,/3.20 kW charging.*63%/);
  for(const age of [91,-6]){
    powerSource.attributes.live_battery.read_at=new Date(Date.now()-age*1000).toISOString();
    assert.match(card._vppLivePower(device).textContent,/unavailable/,'stale or future battery values must not appear live');
  }
  powerSource.attributes.live_battery.read_at=new Date().toISOString();
  powerSource.attributes.live_battery.available=false;
  assert.match(card._vppLivePower(device).textContent,/unavailable/);
  powerSource.attributes.live_battery.available=true;
  const vpp=card._vppQuickActions(device);
  assert.equal(findAll(vpp,'input').find(n=>n.getAttribute('aria-label')==='Start in number').value,'0','fresh page must default to zero');
  assert.equal(findAll(vpp,'select').find(n=>n.getAttribute('aria-label')==='Start in unit').value,'now','fresh page must default to Now');
  assert.ok(vpp.textContent.includes("Quick actions"));
  assert.ok(vpp.textContent.includes("Max charge")&&vpp.textContent.includes("Max discharge"));
  assert.ok(vpp.textContent.includes("Start in")&&vpp.textContent.includes("Run for"));
  assert.equal(findAll(vpp,'input').filter(n=>n.className.includes('vppNumber')).length,2,'each duration needs a number before its unit');
  card._vppTiming.duration={value:2,unit:'hours'};
  assert.equal(card._vppTimingMinutes('duration'),120);
  card._vppTiming.duration={value:1.5,unit:'hours'};
  assert.ok(Number.isNaN(card._vppTimingMinutes('duration')),'require integer values');
  card._vppTiming.duration={value:5,unit:'minutes'};
  card._vppTiming.delay={value:99999,unit:'now'};
  assert.equal(card._vppTimingMinutes('delay'),0,'Now must ignore any filled number');
  const nowPanel=card._vppQuickActions(device);
  assert.equal(findAll(nowPanel,'input').find(n=>n.getAttribute('aria-label')==='Start in number').disabled,true);
  assert.deepEqual(Array.from(findAll(nowPanel,'select').find(n=>n.getAttribute('aria-label')==='Start in unit').children).map(n=>n.value),['now','minutes','hours']);
  assert.deepEqual(Array.from(findAll(nowPanel,'select').find(n=>n.getAttribute('aria-label')==='Run for unit').children).map(n=>n.value),['minutes','hours']);
  card._vppTiming.delay={value:5,unit:'minutes'};
  assert.ok(!/preflight|dry.run|Check status|Safety supervisor/i.test(vpp.textContent));
  const liveVppCalls=[];
  card._hass.callWS=async payload=>{liveVppCalls.push(payload);return {response:{status:
    payload.service==='start_vpp_action'?'scheduled':'stopped',message:'Confirmed'}};};
  const oldVppConfirm=globals.window.confirm;
  globals.window.confirm=()=>false;
  await card._runVppAction(device,'discharge');
  assert.equal(liveVppCalls.length,0,'cancel must send no battery command');
  globals.window.confirm=()=>true;
  card._vppDuration=5;card._vppStartDelay=0;
  await card._runVppAction(device,'discharge');
  assert.equal(liveVppCalls[0].service,'start_vpp_action');
  assert.equal(liveVppCalls[0].service_data.delay_minutes,0,'Now must send zero delay');
  assert.equal(liveVppCalls[0].service_data.duration_minutes,5);
  device.entities.sync_status.attributes.vpp_action={status:'scheduled',direction:'discharge',slot:2};
  const armed=card._vppQuickActions(device);
  assert.ok(findAll(armed,'button').filter(b=>b.textContent!=='Stop & restore').every(b=>b.disabled));
  assert.equal(findAll(armed,'button').find(b=>b.textContent==='Stop & restore').disabled,false);
  await card._runVppAction(device,'charge');
  assert.equal(liveVppCalls.length,1,'second action must be blocked');
  await card._runVppAction(device,'stop');
  assert.equal(liveVppCalls[1].service,'stop_vpp_action');
  device.entities.sync_status.attributes.vpp_action={status:'idle'};
  globals.window.confirm=oldVppConfirm;
  const savedConfirm=globals.window.confirm;
  let modeConfirmations=0,liveMode=1,scanFail=false,writeFail=false;
  const modeCalls=[];
  globals.window.confirm=()=>{modeConfirmations++;return false;};
  card._hass.callWS=async payload=>{
    modeCalls.push(payload.service);
    if(payload.service==='preview_mode_change'){
      if(scanFail)throw Error('inverter offline');
      const target=payload.service_data.target_mode==='time_of_use'?1:0;
      return {response:{status:'DRY_RUN_ONLY',write_sent:false,
        inverter_mode_raw:liveMode,requested_mode_raw:target,change_needed:liveMode!==target,
        fallback_raw:1,charge_enable_mask:0,discharge_enable_mask:0}};
    }
    if(writeFail)throw Error('device changed during confirmation');
    liveMode=payload.service==='supervised_tou_pilot'?1:0;
    return {response:{status:'VERIFIED_BY_MODBUS',write_sent:true,
      after_mode_raw:liveMode,settings_verified_seconds:2.6}};
  };
  for(const age of [-1,-6,179,181,3600]){
    device.entities.operating_mode.attributes.last_verified_read=new Date(Date.now()-age*1000).toISOString();
    const before=modeConfirmations;
    await card._requestMode(device,0,'supervised_self_consumption_pilot');
    assert.equal(modeConfirmations-before,1,'every click must check live data regardless of stale browser readings');
  }
  assert.ok(modeCalls.every(service=>service==='preview_mode_change'),'cancellation must send no mode writes');
  globals.window.confirm=()=>true;
  await card._requestMode(device,0,'supervised_self_consumption_pilot');
  assert.equal(modeCalls.at(-1),'supervised_self_consumption_pilot');
  assert.match(card._modeFeedback,/2.6 s/);
  const beforeNoop=modeCalls.length;
  await card._requestMode(device,0,'supervised_self_consumption_pilot');
  assert.equal(modeCalls.length,beforeNoop+1,'already current mode must only read');
  assert.match(card._modeFeedback,/Already.*verified live/);
  scanFail=true;
  await card._requestMode(device,1,'supervised_tou_pilot');
  assert.equal(modeCalls.at(-1),'preview_mode_change');
  assert.match(card._modeFeedback,/No mode command sent/);
  scanFail=false;writeFail=true;
  const beforeFailure=modeCalls.length;
  await card._requestMode(device,1,'supervised_tou_pilot');
  assert.equal(modeCalls.length,beforeFailure+2,'uncertain write must never retry');
  assert.match(card._modeFeedback,/may already have been sent/);
  card._drafts.set(device.id,{changed:true});
  const beforeDraft=modeCalls.length;
  await card._requestMode(device,1,'supervised_tou_pilot');
  assert.equal(modeCalls.length,beforeDraft,'unsaved draft must be preserved');
  card._drafts.delete(device.id);
  console.log('Mode controls: automatic live scan, cancellation, no-op, offline, uncertain write and draft guards OK');
  globals.window.confirm=savedConfirm;
  device.entities.operating_mode.attributes.last_verified_read=new Date().toISOString();
  const reports=[];
  card._hass.callWS=async payload=>{
    reports.push(payload);
    if(payload.service==="vpp_rehearsal_status")
      return {response:{status:"idle",write_sent:false,
        live_activation_supported:false,can_dispatch:false,
        audit:[],baseline_check:"not_checked"}};
    if(payload.service==="start_vpp_safety_rehearsal")
      return {response:{status:"rehearsal_scheduled",write_sent:false,
        live_activation_supported:false,can_dispatch:false,
        audit:[{time_utc:new Date().toISOString(),event:"rehearsal_journaled"}],
        direction:"discharge",ends_utc:new Date().toISOString(),
        baseline_hash:"abc",baseline_check:"verified_at_start"}};
    if(payload.service==="cancel_vpp_safety_rehearsal")
      return {response:{status:"rehearsal_cancelled",write_sent:false,
        live_activation_supported:false,can_dispatch:false,
        audit:[],direction:"discharge",baseline_check:"not_checked"}};
    throw Error("Unexpected service called: "+payload.service);
  };
  await card._callVppSupervisor(device,"vpp_rehearsal_status",{});
  assert.equal(reports[0].service,"vpp_rehearsal_status");
  assert.equal(card._vppSupervisorData.status,"idle");
  card._vppPreviewReport={
    status:"VPP_PREFLIGHT_ONLY",preflight_passed:true,
    direction:"discharge",duration_minutes:5,
    write_sent:false,live_activation_supported:false
  };
  const supervisorPanel=card._vppSupervisorPanel(device);
  const rehearse=findAll(supervisorPanel,"button").find(
    b=>b.textContent==="Run dry-run rehearsal");
  assert.ok(rehearse?.listeners.click,"simulated watchdog starts only after preflight");
  await rehearse.listeners.click();
  assert.equal(reports[1].service,"start_vpp_safety_rehearsal");
  assert.equal(reports[1].service_data.confirmation,
    "SIMULATE ONLY - NO INVERTER WRITES");
  assert.equal(card._vppSupervisorData.status,"rehearsal_scheduled");
  const cancelPanel=card._vppSupervisorPanel(device);
  const cancelButton=findAll(cancelPanel,"button").find(b=>b.textContent==="Cancel rehearsal");
  assert.ok(cancelButton);
  await cancelButton.listeners.click();
  assert.equal(reports[2].service,"cancel_vpp_safety_rehearsal");
  assert.equal(card._vppSupervisorData.status,"rehearsal_cancelled");
  assert.ok(!reports.some(r=>["apply_schedules","supervised_tou_pilot",
    "start_vpp_dispatch","supervised_self_consumption_pilot"].includes(r.service)),
    "safety rehearsals must not invoke any Modbus-writing service");

  // Four-page navigation must physically isolate inverter writes from
  // the read-only Energy page, not merely hide them behind collapsed details.
  // Keep TOU draft changes when navigating to Energy and back.
  const controlRoleStates={
    operating_mode:"Time-of-use",
    outside_schedule:"Self-consumption",
    charge_count:"0",discharge_count:"0",
    charge_schedules:"0",discharge_schedules:"0",
    sync_status:"Verified"
  };
  for(const [role,source] of Object.entries(device.entities)){
    const id="sensor.saj_tou_test_"+role;
    states[id]={entity_id:id,state:controlRoleStates[role],
      attributes:{
        ...source.attributes,saj_tou_role:role,saj_tou_entry_id:device.id
      }};
  }
  // Battery export is a separate explicit setting, never silently enabled by
  // rendering, mode switching or schedule saving. Exercise the actual handler.
  const outside=states['sensor.saj_tou_test_outside_schedule'];
  outside.attributes.raw_tou_battery_export_code=0;
  outside.attributes.last_verified_read=new Date().toISOString();
  const exportCard=new Current(),exportCalls=[];
  exportCard._page='control';
  exportCard._hass={states,config:{time_zone:'Australia/Adelaide'},callWS:async request=>{
    exportCalls.push(request);
    return {response:{status:'TOU_EXPORT_VERIFIED_BY_MODBUS',write_sent:true,
      after_permission_raw:request.service_data.target,mode_unchanged:true,
      fallback_unchanged:true,charge_and_discharge_unchanged:true}};
  }};
  exportCard.render();
  assert.ok(find(exportCard.shadowRoot,'touExportControl').textContent.includes('Blocked'));
  assert.equal(exportCalls.length,0,'rendering must never enable exports');
  const originalConfirm=globals.window.confirm;
  let exportConfirmations=0;
  globals.window.confirm=()=>{exportConfirmations++;return false;};
  await find(exportCard.shadowRoot,'touExportButton').listeners.click();
  assert.equal(exportCalls.length,0,'cancelled export permission must not call a service');
  globals.window.confirm=()=>{exportConfirmations++;return true;};
  await find(exportCard.shadowRoot,'touExportButton').listeners.click();
  assert.equal(exportConfirmations,2,'each action has exactly one confirmation');
  assert.equal(exportCalls.length,1);
  assert.equal(exportCalls[0].service,'supervised_tou_battery_export');
  assert.equal(exportCalls[0].service_data.target,1);
  assert.equal(exportCalls[0].service_data.expected_permission,0);
  assert.equal(exportCalls[0].service_data.confirmation,'I ALLOW BATTERY EXPORT DURING TOU');
  assert.equal(exportCalls[0].service_data.expected_charge.length,0);
  assert.ok(find(exportCard.shadowRoot,'touExportControl').textContent.includes('Blocked'),
    'do not optimistically change the published permission');
  outside.attributes.raw_tou_battery_export_code=1;
  exportCard.hass=exportCard._hass;
  assert.equal(find(exportCard.shadowRoot,'touExportButton').textContent,'Block battery export');
  exportCard._drafts.get(device.id).changed=true;exportCard.render();
  assert.equal(find(exportCard.shadowRoot,'touExportButton').disabled,true);
  await exportCard._changeTOUExport(device,0);
  assert.equal(exportCalls.length,1,'unsaved schedule edits block the permission write');
  exportCard._drafts.get(device.id).changed=false;
  outside.attributes.last_verified_read=new Date(Date.now()-600000).toISOString();
  await exportCard._changeTOUExport(device,0);
  assert.equal(exportCalls.length,1,'stale permission readback must block writes');
  outside.attributes.last_verified_read=new Date().toISOString();
  outside.attributes.raw_tou_battery_export_code=0;
  globals.window.confirm=originalConfirm;
  console.log('TOU export: explicit confirmation, exact payload, authoritative readback, stale/draft guards OK');
  card._page="energy";
  card._historyData={solar:[],home:[],battery:[],gridImport:[],gridExport:[]};
  card.render();
  const navigate=label=>{
    const nav=find(card.shadowRoot,"sajNav");
    assert.ok(nav,"navigation must be present");
    const tabs=findAll(nav,"button");
    const target=tabs.find(b=>b.textContent===label);
    assert.ok(target,"expected nav tab "+label);
    target.listeners.click();
    const active=findAll(find(card.shadowRoot,"sajNav"),"button")
      .filter(b=>b.getAttribute("aria-current")==="page");
    assert.equal(active.length,1,"exactly one active page");
    assert.equal(active[0].textContent,label);
  };
  assert.deepEqual(
    findAll(find(card.shadowRoot,"sajNav"),"button").map(b=>b.textContent),
    ["Energy","Control","Costs & savings","Solar forecast"],
    "Energy, Control, Costs and Solar forecast should be separate tabs");
  assert.equal(card._page,"energy","Energy is the safe initial page");
  assert.ok(find(card.shadowRoot,"energyOverview"));
  assert.ok(find(card.shadowRoot,"liveHistory"),
    "Historic Data stays on read-only Energy page");
  assert.ok(find(card.shadowRoot,"costSection"),
    "read-only cost overview stays visible on Energy");
  assert.equal(find(card.shadowRoot,"controlPanel"),undefined);
  assert.equal(find(card.shadowRoot,"vppQuickActions"),undefined);
  assert.ok(!card.shadowRoot.textContent.includes("Save schedule changes to inverter"),
    "Energy must not render any schedule write controls");
  const beforeNavServiceCount=liveVppCalls.length;
  navigate("Control");
  assert.equal(card._page,"control");
  assert.ok(find(card.shadowRoot,"vppQuickActions"));
  assert.ok(find(card.shadowRoot,"controlPanel"));
  assert.ok(find(card.shadowRoot,"scheduleGrid"));
  assert.equal(find(card.shadowRoot,"energyOverview"),undefined,
    "Live energy/history is not duplicated on Control");
  assert.equal(find(card.shadowRoot,"costSection"),undefined,
    "Cost summary remains read-only on Energy");
  const savedDraft=card._drafts.get(device.id);
  assert.ok(savedDraft,"TOU draft is retained for the selected inverter");
  savedDraft.changed=true;
  navigate("Energy");
  assert.equal(card._drafts.get(device.id),savedDraft,
    "navigating to Energy must not discard unsaved schedule edits");
  assert.equal(card._drafts.get(device.id).changed,true);
  navigate("Control");
  assert.equal(card._drafts.get(device.id).changed,true,
    "navigating back to Control must show the same unsaved draft");
  assert.ok(card.shadowRoot.textContent.includes("Unsaved changes"));
  // Safe Monitor readings change every ~10 seconds; this must NOT force
  // a new rendering of the active Control editor or lose input focus.
  card.hass=card._hass; // establish observed device/energy signatures
  const liveControlTree=card.shadowRoot.children[1];
  states["sensor.saj_h2_safe_monitor_total_solar_power"].state="12345";
  card.hass=card._hass;
  assert.equal(card.shadowRoot.children[1],liveControlTree,
    "new live energy readings cannot redraw focused Control editors");
  powerSource.attributes.live_battery={available:true,read_at:new Date().toISOString(),power_w:1500,soc_percent:62};
  powerSource.last_updated=new Date(Date.now()+100).toISOString();
  card.hass=card._hass;
  assert.equal(card.shadowRoot.children[1],liveControlTree,'live battery update must only replace its own readout');
  assert.match(find(card.shadowRoot,'vppLivePower').textContent,/1.50 kW discharging.*62%/);
  assert.equal(card._drafts.get(device.id).changed,true);
  navigate("Costs & savings");
  assert.ok(find(card.shadowRoot,"costEditorShell"));
  assert.equal(find(card.shadowRoot,"vppQuickActions"),undefined);
  assert.equal(find(card.shadowRoot,"controlPanel"),undefined);
  navigate("Solar forecast");
  assert.ok(find(card.shadowRoot,"forecastDay"));
  assert.equal(find(card.shadowRoot,"controlPanel"),undefined);
  navigate("Energy");
  assert.ok(find(card.shadowRoot,"energyOverview"));
  assert.equal(liveVppCalls.length,beforeNavServiceCount,
    "switching tabs and receiving telemetry must never send a service call");
  // Reset test state for existing detailed costs/forecast checks.
  savedDraft.changed=false;
  states["sensor.saj_h2_safe_monitor_total_solar_power"].state="12410";
  card._page="energy";
  const costs=card._costPage();
  assert.equal(find(costs,"costEditorShell").open,false,
    "already configured tariff editor should be folded away");
  assert.equal(find(costs,"costBreakdown").open,false,
    "cost breakdown should start collapsed");
  assert.ok(costs.textContent.includes("Edit electricity tariffs"));
  const today=new Date();today.setHours(0,0,0,0);
  card._forecastHistoryDate=today.toLocaleDateString("en-CA");
  card._forecastHistoryFetchedAt=Date.now();
  card._forecastHistoryData=[
    {t:today.getTime()+8*3600000,y:1500},
    {t:today.getTime()+8*3600000+10*60000,y:2000}
  ];
  const forecast=card._forecastPage();
  const chart=find(forecast,"actualForecast");
  assert.ok(chart,"actual/projected chart appears");
  const svg=find(chart,"forecastSvg");
  assert.ok(svg?.listeners.pointermove&&svg.listeners.pointerdown&&
    svg.listeners.keydown,"forecast SVG supports hover tap and keyboard");
  svg.listeners.pointermove({clientX:450});
  assert.ok(find(chart,"forecastTooltip").textContent.includes("Forecast"));
  assert.ok(find(chart,"forecastTooltip").textContent.includes("Recorded"));
  const dayBar=find(forecast,"forecastDay");
  assert.ok(dayBar?.listeners.pointerenter&&dayBar?.listeners.focus);
  dayBar.listeners.pointerenter();
  assert.ok(find(forecast,"forecastBarTooltip").textContent.includes("Forecast for"));
  assert.equal(find(forecast,"forecastHourly").open,false,
    "hourly forecast list should be collapsed by default");
  assert.equal(find(forecast,"forecastSettingsShell").open,false,
    "configured system settings should be collapsed");
  // A cold-start weather outage must not turn saved learning into fake zeros.
  const previousForecast=states[forecastId];
  states[forecastId]={...previousForecast,state:'unavailable',attributes:{
    saj_tou_role:'editable_forecast',settings:previousForecast.attributes.settings,
    weather_available:false,forecast_data_available:false,
    learning:{clear_sky_hours:51,historical:{approved:true,status:'Validated calibration applied'},
      issued_forecast_accuracy:{days_scored:35,mae_kwh:8.97}}
  }};
  const offlineForecast=card._forecastPage();
  assert.match(find(offlineForecast,'forecastLearning').textContent,/51 h/);
  assert.match(find(offlineForecast,'forecastLearning').textContent,/Validated/);
  assert.match(find(offlineForecast,'forecastLearning').textContent,/35 saved predictions scored/);
  assert.match(offlineForecast.textContent,/Weather forecast unavailable/);
  delete states[forecastId].attributes.learning;
  const unknownLearning=find(card._forecastPage(),'forecastLearning').textContent;
  assert.ok(!unknownLearning.includes('0 h')&&!unknownLearning.includes('0 saved predictions scored'),
    'missing learning metadata must be unavailable, never a fabricated reset to zero');
  states[forecastId]=previousForecast;
  // GitHub's Ubuntu runner includes Chrome. Keep Node-only development usable.
  const chrome=process.env.CHROME_BIN||"/usr/bin/google-chrome";
  if(fs.existsSync(chrome)){
    const {execFileSync}=require("node:child_process");
    const fixture=require("node:url").pathToFileURL(path.join(__dirname,"history_chart_browser.html"));
    const result=execFileSync(chrome,["--headless","--disable-gpu","--disable-background-networking","--log-level=3",
      "--dump-dom",fixture.href],{encoding:"utf8",timeout:30000});
    assert.match(result,/<body>\s*HISTORY_BROWSER_OK\s*<\/body>/,result.slice(-1200));
    console.log("Chrome history SVG test at 1450px and 360px OK");
    const dashboardFixture=require("node:url").pathToFileURL(path.join(__dirname,"dashboard_browser_matrix.html"));
    const dashboardResult=execFileSync(chrome,["--headless","--disable-gpu","--disable-background-networking",
      "--log-level=3","--allow-file-access-from-files","--virtual-time-budget=3000",
      "--dump-dom",dashboardFixture.href],{encoding:"utf8",timeout:30000});
    assert.match(dashboardResult,/<body>\s*DASHBOARD_MATRIX_OK /,dashboardResult.slice(-2500));
    console.log("Chrome dashboard at 1450px and 360px: tabs, chart height, slots, power, weekdays, drafts, conflict and cancelled Save OK");
  }
  console.log("Frontend smoke: guide copy, compact costs, forecast pointer/touch/keyboard and bars OK");
}
main().catch(err=>{console.error(err);process.exitCode=1;});
