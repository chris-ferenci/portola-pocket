// Run through Figma use_figma with config from figma-world.json.
// Each exported zone is independent; portal pair IDs link their gameplay.
if(config.version!==2 || !Array.isArray(config.zones))throw new Error('Use the version 2 zone configuration.');
const zones=[];
for(const z of config.zones){
  const map=await figma.getNodeByIdAsync(z.mapNodeId);
  if(!map||map.type!=='FRAME')throw new Error('Missing zone frame: '+z.id);
  const origin=map.absoluteTransform;
  const geometry=node=>{
    const t=node.absoluteTransform;
    if(Math.abs(t[0][0]-1)>0.001||Math.abs(t[1][1]-1)>0.001||Math.abs(t[0][1])>0.001||Math.abs(t[1][0])>0.001)throw new Error('Keep gameplay markers unrotated and unscaled: '+node.name);
    return{x:t[0][2]-origin[0][2],y:t[1][2]-origin[1][2],width:node.width,height:node.height};
  };
  const solids=[],actors=[],portals=[],lights=[];const arrivals=new Map();let spawn=null;
  for(const object of map.children){
    if(object.type!=='FRAME'||!object.name.startsWith('World / '))continue;
    const logic=object.children.find(n=>n.name==='GAMEPLAY · keep hidden');
    if(!logic||logic.type!=='FRAME')throw new Error('Missing gameplay markers: '+object.name);
    if(logic.visible)throw new Error('Hide GAMEPLAY before export: '+object.name);
    if(!object.visible)throw new Error('Do not hide world objects without updating their gameplay: '+object.name);
    for(const n of logic.children){
      if(n.name.startsWith('LIGHT|'))lights.push({id:n.name.split('|')[1],...geometry(n)});
      if(n.name.startsWith('SOLID|'))solids.push({...geometry(n),owner:object.name});
      if(n.name.startsWith('ACTOR|')){const[,id,name]=n.name.split('|');actors.push({id,name,...geometry(n)});}
      if(n.name.startsWith('PORTAL|')){const id=n.name.split('|')[1],definition=z.portals.find(p=>p.id===id);if(!definition)throw new Error('Unknown portal '+id);portals.push({...definition,...geometry(n)});}
      if(n.name.startsWith('ARRIVAL|')){const id=n.name.split('|')[1];if(arrivals.has(id))throw new Error('Duplicate arrival '+id);arrivals.set(id,geometry(n));}
      if(n.name==='SPAWN'){if(spawn)throw new Error('Duplicate SPAWN in '+z.id);spawn=geometry(n);}
    }
  }
  for(const p of portals){p.arrival=arrivals.get(p.id);if(!p.arrival)throw new Error('Missing arrival '+p.id);}
  if(arrivals.size!==portals.length)throw new Error('Unpaired arrival markers in '+z.id);
  const palettes=z.palettes.map((p,slot)=>({...p,slot,colors:[]}));
  for(const item of config.variables){
    const v=await figma.variables.getVariableByIdAsync(item.id);
    if(!v||v.resolvedType!=='COLOR')throw new Error('Missing color variable '+item.id);
    const color=v.resolveForConsumer(map).value;
    if(typeof color!=='object'||!('r'in color)||('a'in color&&color.a!==1))throw new Error('Palette colors must resolve to opaque RGB values.');
    palettes[item.slot].colors[item.shade]=[color.r,color.g,color.b].map(c=>Math.round(c*255).toString(16).padStart(2,'0')).join('').toUpperCase();
  }
  zones.push({id:z.id,sceneId:z.sceneId,mapNodeId:z.mapNodeId,width:map.width,height:map.height,solids,actors,portals,spawn,palettes,lights});
}
return{version:2,fileKey:config.fileKey,entryZoneId:config.entryZoneId,zones};
