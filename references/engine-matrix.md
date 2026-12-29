# Engine Capability Matrix

Use this table to choose the primary path and the fallback for each pass. It reflects the API families documented in the engine adapters, not a guarantee that every feature is enabled in a given project. Always confirm against the installed engine version and the scan output.

## Primary paths by pass

| Pass | Three.js (r183–r188) | Godot 4.4–4.7 | Unity 6 HDRP | Unity 6 URP | Unreal Engine 5.4–5.7 | Generic |
|---|---|---|---|---|---|---|
| 1 Lofting | Custom BufferGeometry loft with parallel-transport frames; MeshPhysicalMaterial, matte base. | SurfaceTool/ArrayMesh or DCC asset; StandardMaterial3D/ORMMaterial3D matte. | DCC/ProBuilder/Splines; HDRP Lit matte. | DCC/ProBuilder/Splines; URP Lit matte. | DCC; Nanite Static/Skeletal Mesh; Substrate or Lit matte. | Procedural loft builder; matte PBR base. |
| 2 Clearcoat | MeshPhysicalMaterial clearcoat + PMREM environment. | StandardMaterial3D clearcoat + sky/ReflectionProbe. | HDRP Lit Coat Mask + HDRI sky/probes. | Lit clear coat if available, else Shader Graph Clear Coat. | Clear Coat pin or Substrate coat slab; SkyLight/Lumen. | Layered dielectric coat lobe over base PBR. |
| 3 Rigging | SkinnedMesh + Skeleton + CCDIK/SkeletonHelper; custom spring/cloth or physics addon. | Skeleton3D + SkeletonModifier3D IK (4.6+) / SkeletonIK3D legacy + SpringBoneSimulator3D + SoftBody3D. | Animator + Animation Rigging IK + Cloth component + blendshapes. | Same as HDRP; lighter cloth/IK budget. | Skeletal Mesh + Control Rig/IK Rig + Anim Dynamics + Chaos Cloth. | Skinning, FABRIK/CCD, XPBD cloth, contact IK. |
| 4 Displacement | Dense chunked geometry / pre-displaced mesh; no native tessellation in WebGL; vertex displacement via shader/TSL. | Dense mesh + vertex displacement in ShaderMaterial; no spatial tessellation; HeightMapShape3D collision. | HDRP Lit Tessellation with height map; collider/kerb physics. | Dense mesh + Shader Graph vertex displacement or compute; no built-in tessellation. | Nanite Tessellation (5.4+) or high-density Nanite mesh + WPO/VHM; real kerb collision. | Height field → mesh/tessellation; POM fallback; matching collider. |
| 5 Instancing | InstancedMesh / InstancedBufferGeometry + per-instance attributes; VAT/phase shader. | MultiMeshInstance3D + custom data + spatial chunks + shader animation. | DrawMeshInstancedIndirect/BatchRendererGroup or Entities Graphics; VAT. | Same as HDRP; Entities Graphics or indirect draws. | HISM/ISM + per-instance custom data; PCG; Mass Crowd; VAT/WPO. | GPU instance buffers + indirect draws + VAT. |
| 6 Raymarching | Fullscreen ShaderPass (WebGL) or TSL node (WebGPU); depth-aware composite. | Sky shader raymarch or full-screen ColorRect with depth; FogVolume/volumetric fog for mist. | HDRP Volumetric Clouds or Custom Pass full-screen raymarch. | FullScreenPassRendererFeature / ScriptableRendererFeature raymarch. | Volumetric Cloud + SkyAtmosphere, or Post Process Material raymarch. | Ray-box slab + density field + light march + HG/Beer–Lambert. |
| 7 Shadows | SunLight/CSM + PCFShadowMap (r186+); GTAO/SSAO; blob/capsule contact. | DirectionalLight3D PSSM + light_angular_distance PCSS + contact shadows + SSAO. | VSM/CSM + Contact Shadows volume + SSAO + angular diameter/PCSS. | Cascades + soft shadows + SSAO feature + contact decals/capsule. | VSM + Source Angle + SSAO/DFAO + Capsule Shadows + Lumen. | CSM + PCSS + contact AO + capsule/blob shadows. |
| 8 Reflections | Planar RT/Reflector + custom wet shader (WebGL); reflector()/ssr() nodes (WebGPU). | Planar mirror camera + SubViewport + custom wet shader; SSR + ReflectionProbe fallback. | Planar Reflection Probe + SSR volume override + wet Lit material. | Custom planar reflection + SSR feature or reflection probes. | Lumen Reflections + Planar Reflection actor for hero ground + wet material. | Planar reflection matrix + oblique clip + SSR fallback + ripple normals. |
| 9 Particles | Instanced velocity-stretched quads/GPU compute; soft depth fade; forward-scatter term. | GPUParticles3D + ParticleProcessMaterial/custom particles shader; collision + sub-emitters + FogVolume. | VFX Graph (velocity orient/stretch, collision, sub-emitter) + local volumetric fog. | VFX Graph (URP) or Shuriken + custom particle shader. | Niagara GPU emitters, ribbons/sprites, collision, local fog volumes. | Analytic/GPU particle system with stretched billboards and forward scattering. |
| 10 Bloom | UnrealBloomPass + OutputPass (WebGL); bloom() node + RenderPipeline (WebGPU). | Environment glow with HDR threshold, additive/screen blend, fixed exposure. | HDRP Volume Bloom + fixed/bracketed exposure + tonemapping. | URP Volume Bloom + fixed/bracketed exposure. | Post Process Volume Bloom + locked exposure + tone curve. | Threshold + soft knee + mip-chain blur + additive composite before tonemap. |

## Decision rules

1. **Prefer the highest-quality path the project already uses.** Do not migrate a shipping URP/WebGL project to HDRP/WebGPU just for `/realistic` unless the user asks for an engine/pipeline upgrade. Use the best available path and document the tier.
2. **Planar reflections beat SSR for the hero wet ground.** SSR/Lumen is good for general wet surfaces and fills gaps; the mirror-like hero road should use planar reflection so off-screen hero/trees/lamps still appear.
3. **Real geometry beats normal maps for pass 4 near the camera.** If the engine lacks tessellation, use dense chunked meshes/pre-displaced meshes; POM is a fallback tier, not a full pass.
4. **One unified weather state beats per-pass switches.** All engines should drive sky, key light, ambient, wetness, puddle mask, particles, exposure, and bloom from one controller or Volume weight set.
5. **Instancing targets are tiers.** 40,000 is the high-tier reference. On mobile or integrated GPUs, scale count/distance and record the active tier; do not silently claim 40,000.
6. **Automation boundary matters.** Three.js and Godot are text-first and easier to script end-to-end. Unity/Unreal often need editor scripts or manual asset steps; if you cannot run the editor, deliver the code/asset changes plus exact manual steps and mark the pass `UNVERIFIED` until captured.

## Fallback ladder

| Pass | High tier | Medium tier | Low tier / fallback (must be labelled) |
|---|---|---|---|
| 1–2 | Full loft, layered clearcoat, HDRI/probes | Simplified loft, coat, smaller probe | Matte base + subtle coat; no faked gloss |
| 3 | Full skeleton + IK + simulated cloth/leather | Reduced cloth resolution/bones | Correctives/pose-space folds + spring secondary |
| 4 | Dense displacement near camera + real kerb collision | Reduced density/range, simplified collision | Normal/parallax + camera impulse from ridge crossings (partial pass) |
| 5 | 40,000 GPU-animated instances | 15,000–25,000, shorter shadows | 5,000–10,000, impostors, no far shadows |
| 6 | 32–64 steps, light march, temporal | 16–32 steps, half-res | Baked cloud layers/procedural sky (partial pass) |
| 7 | CSM/VSM + PCSS + contact AO | CSM + soft PCF + contact AO | Single cascade + contact AO/capsule (contact must stay sharp) |
| 8 | Planar reflection + SSR/probes + ripples | Half-res planar + probes | SSR/probe-only (misses off-screen objects; partial pass) |
| 9 | 5k–20k drops per trail + mist | 1.5k–5k drops + mist | 500–1.5k drops, no sub-emitters |
| 10 | Full HDR bloom + locked exposure | Reduced bloom quality | Tight threshold, low strength, same dark guard |

## What "works on any engine" means

The algorithms are engine-neutral; the adapters only supply API names and integration points. If an engine is not listed, use `engines/generic.md` and map its renderer onto the same tiers: can it render to an HDR target, read depth, render a mirrored camera, draw instanced geometry, run a full-screen shader, and simulate particles? Those six capabilities cover the entire pipeline.
