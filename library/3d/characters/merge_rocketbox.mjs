import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

const [,, avatarPath, animPath, outPath] = process.argv;
if (!avatarPath || !animPath || !outPath) {
  console.error('Usage: node merge_rocketbox.mjs <avatar.glb> <anims.glb> <out.glb>');
  process.exit(2);
}

const avatarDoc = await io.read(avatarPath);
const animDoc = await io.read(animPath);

const avatarNodes = new Map();
for (const n of avatarDoc.getRoot().listNodes()) {
  if (n.getName()) avatarNodes.set(n.getName(), n);
}

const dstBuf = avatarDoc.getRoot().listBuffers()[0] || avatarDoc.createBuffer();
let merged = 0;

for (const srcAnim of animDoc.getRoot().listAnimations()) {
  const dstAnim = avatarDoc.createAnimation(srcAnim.getName());
  const samplerMap = new Map();
  for (const ch of srcAnim.listChannels()) {
    const srcTarget = ch.getTargetNode();
    if (!srcTarget) continue;
    const dstTarget = avatarNodes.get(srcTarget.getName());
    if (!dstTarget) continue;
    const srcSampler = ch.getSampler();
    if (!srcSampler) continue;

    let dstSampler = samplerMap.get(srcSampler);
    if (!dstSampler) {
      const inAcc = srcSampler.getInput();
      const outAcc = srcSampler.getOutput();
      const dstIn = avatarDoc.createAccessor()
        .setType(inAcc.getType())
        .setArray(inAcc.getArray().slice())
        .setBuffer(dstBuf);
      const dstOut = avatarDoc.createAccessor()
        .setType(outAcc.getType())
        .setArray(outAcc.getArray().slice())
        .setBuffer(dstBuf);
      dstSampler = avatarDoc.createAnimationSampler()
        .setInput(dstIn)
        .setOutput(dstOut)
        .setInterpolation(srcSampler.getInterpolation());
      dstAnim.addSampler(dstSampler);
      samplerMap.set(srcSampler, dstSampler);
    }

    const dstCh = avatarDoc.createAnimationChannel()
      .setTargetNode(dstTarget)
      .setTargetPath(ch.getTargetPath())
      .setSampler(dstSampler);
    dstAnim.addChannel(dstCh);
  }
  merged++;
}

for (const e of avatarDoc.getRoot().listExtensionsUsed()) {
  if (e.extensionName === 'EXT_meshopt_compression') e.dispose();
}
await io.write(outPath, avatarDoc);
console.log(`Merged ${merged} native animations into ${outPath}`);
