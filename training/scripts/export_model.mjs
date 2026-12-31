// Regenerate the versioned training model from the browser's canonical MJCF generator.
// Keep the model byte-identical to V2's default; Python adds cameras and varies parameters without editing topology.
import {writeFileSync,readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {xml,settings} from '../../dist/physics.mjs';
const model=fileURLToPath(new URL('../openhand_rl/model_t.xml',import.meta.url));
const metadata=fileURLToPath(new URL('../openhand_rl/model_defaults.json',import.meta.url));
const mjcf=xml(settings)+'\n',defaults=JSON.stringify(settings,null,2)+'\n';
if(process.argv.includes('--check')){
 if(readFileSync(model,'utf8')!==mjcf||readFileSync(metadata,'utf8')!==defaults)throw Error('Training model differs from dist/physics.mjs. Run node training/scripts/export_model.mjs.');
 console.log('PASS training MJCF and defaults match exact browser source');
}else{writeFileSync(model,mjcf);writeFileSync(metadata,defaults);console.log('Exported canonical V2 MJCF and defaults');}
