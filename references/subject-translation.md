# Subject Translation — From the Motorcycle Demo to Any Game

The ten passes are not about motorcycles. They are about **form, layers, motion, ground, crowds, atmosphere, light, wet surfaces, particles, and highlight discipline**. Fill the slots below for the game in front of you, then apply the same pass order.

## Fill these slots first

| Slot | Question | Motorcycle demo | Your game |
|---|---|---|---|
| Hero subject | What does the player look at most, or control? | Sport bike | ? |
| Material layer | Which surface gets the thin glossy coat? | Paint + clearcoat | ? |
| Animated actor | What has a skeleton and contacts? | Rider | ? |
| Ground surface | What must feel physically textured? | Tarmac + kerbs | ? |
| Instanced population | What is modeled once and drawn many times? | 40,000 fans | ? |
| Atmosphere | What volume does the camera look through? | Cloud field | ? |
| Shadow story | Where are the contact points that must not hover? | Tyres + rider | ? |
| Wet surface | What becomes a mirror in the storm? | Road | ? |
| Trailing particles | What dense plume follows the hero? | Water off rear tyre | ? |
| Final light | Where does the low sun sit for bloom? | Straight ahead | ? |

## Genre translation table

| Pass | Racing / vehicle | Character action / adventure | FPS / shooter | Open world / RPG | RTS / isometric / swarm | Space / flight |
|---|---|---|---|---|---|---|
| 1 Lofting | Body panels, fairings, wheels as continuous lofts | Body, armour, cloth panels, props | Weapon, arms, gloves, environment kit | Hero, buildings, props, terrain contours | Unit silhouettes, buildings, vehicles | Hull, wings, engine nacelles, station modules |
| 2 Clearcoat | Paint, visor, carbon lacquer | Armour lacquer, wet leather sheen, polished metal trim | Gun finish, visor, helmet, wet weapon | Lacquered wood, glazed tile, polished armour | Painted shields, lacquered roofs, glossy carapaces | Hull panels, canopy glass, coated ceramics |
| 3 Rigging | Rider hang-off, knee/peg/hand IK, leather folds | Hero + NPC skeleton, foot/hand IK, cape/coat cloth | Arms/weapon rig, sway, reload contacts, glove folds | Hero, mounts, cloth, hair, equipment | Unit rigs, banners, formations, cavalry, siege engines | Hands on stick, pilot/seat, gimbal/landing gear |
| 4 Displacement | Stones, cracks, ridged kerbs + shake | Cobbles, roots, masonry, stairs + footstep shake | Pitted metal, broken concrete, rubble | Terrain, roads, ruins, snow/rock | Rocky ground, trenches, city streets | Asteroid/regolith, hull plating, deck grates |
| 5 Instancing | 40,000 spectators with outfits/heights/timing | 40,000 leaves/petals, city crowd, birds | 40,000 swarm drones, debris, rain-hungry foliage | 40,000 crowd/grass/trees/flowers | 40,000 soldiers/units/trees | 40,000 asteroids/drones/debris pieces |
| 6 Raymarching | Cloud field toward sun, same light | Volumetric mist, smoke, storm sky | Smoke/gas/clouds, god rays | Volumetric clouds, fog banks, swamp mist | Storm/cloud layer over battlefield | Nebula/gas field, planetary atmosphere |
| 7 Shadows | Crisp tyre contact, soft distance, dark underside | Foot/hand contact, cape shadow, underbody AO | Weapon/arm contact, grounded props, low-sun shadows | Character grounding, building shadows, forest floor | Unit contact blobs + cascades, no floating battalions | Gear/landing contact, hard vacuum shadows |
| 8 Reflections | Wet road mirrors hero, trees, red lamps | Wet cobbles mirror torches, banners, hero | Wet deck/puddles mirror lights, hero, drones | Rainy streets, puddles, wet market, torches | Wet battlefield/streets mirror fires and units | Wet landing pad / polished deck mirrors lights |
| 9 Particles | Dense spray off rear tyre, low mist, stretched drops | Footstep splashes, cloak mist, water trails, breath | Thruster wash, steam vents, rain splashes | Horse spray, waterfall mist, footsteps in puddles | Rain splashes, dust/mud from units, river spray | Engine wash, venting gas, ice crystals, mist |
| 10 Bloom | Low sun ahead, glints, backlit spray, lamps | Low sun through gate, backlit rain, torches | Muzzle flashes, low sun, wet glints, sparks | Low sun, wet highlights, lanterns, backlit rain | Low sun on wet battlefield, fire glints | Star/sun, specular glints, backlit vented mist |

## Worked mini-briefs

### A. Three.js browser street-racing game

- **Hero:** player car (or bike) with body kit and glass; **layer:** paint clearcoat and glass.
- **Actor:** driver silhouette + suspension arms; IK is minimal, so spend pass 3 on suspension travel, steering links, and cloth/strap secondary motion.
- **Ground:** wet city tarmac; kerbs with real ridges; collisions shared with visuals.
- **Instances:** 40,000 spectators along the circuit, 8–12 outfit batches, phase offsets, LOD chunks.
- **Atmosphere:** raymarched cloud field over the city, calibrated so the dry frame luminance is unchanged.
- **Shadows:** CSM/SunLight near cascade tight on the car; GTAO/contact blob under the chassis.
- **Wet surface:** planar reflection RT of the actual scene, puddle mask in the road shader, rain-ring ripples, red tail-lamp/traffic-light streaks.
- **Spray:** GPU stretched quads off rear tyres, low mist, backlit when the sun breaks ahead.
- **Final light:** low sun down the straight, bloom thresholded to sun, glints, and spray rims only.

### B. Godot third-person action game in a rain-soaked courtyard

- **Hero:** player character in layered leather/cloth; **layer:** wet leather sheen, lacquered shield, polished trim.
- **Actor:** `Skeleton3D` + `SkeletonModifier3D` IK (4.6+) for foot/hand contact, `SpringBoneSimulator3D` for straps/cape, `SoftBody3D` or corrective folds for coat/leather.
- **Ground:** cobblestones with real height displacement, puddles in low spots, root/step ridges that nudge the camera on footfalls.
- **Instances:** 40,000 courtyard leaves/petals or a festival crowd in the square; MultiMesh batches with custom-data phase and height scale.
- **Atmosphere:** storm cloud sky shader; `FogVolume` + volumetric fog for low mist; same mean luminance before the storm.
- **Shadows:** PSSM 4-split sun with `light_angular_distance` PCSS, contact shadows + SSAO; feet planted, nothing hovering.
- **Wet surface:** planar mirror camera for the courtyard floor, ripple normals, torches/braziers as emissive geometry; SSR + ReflectionProbe for walls.
- **Spray:** footstep splash plumes and low ground mist, not tyre spray; backlit by the low sun.
- **Final light:** sun breaks through the gate straight ahead; glow only on sun, wet glints, torch flames, backlit rain.

### C. Unity URP sci-fi shooter with a 40,000-drone swarm

- **Hero:** weapon/arms and a landing pad; **layer:** gun finish, visor, wet deck.
- **Actor:** rigged arms with Animation Rigging IK; recoil/sway contacts; cloth on sleeves/gloves via lightweight constraints or correctives.
- **Ground:** deck plating with real pitted displacement near the camera, grooved ridges that transmit a subtle camera/shake impulse on landing gear or footsteps.
- **Instances:** 40,000 swarm drones via Entities Graphics or indirect draws, per-instance phase/speed/colour; clusters by variant; no GameObjects.
- **Atmosphere:** full-screen raymarch via a URP renderer feature, depth-aware, half-res; calibrate mean luminance.
- **Shadows:** URP cascades + SSAO + contact decals; hero and pad edges grounded.
- **Wet surface:** custom planar reflection RT for the wet landing pad (URP has no built-in planar probe), SSR fallback on other surfaces, ripple normals, emissive warning lights reflected.
- **Spray:** drone thruster wash/steam instead of tyre spray, stretched droplets, low mist, backlit by the low sun.
- **Final light:** low sun aligned with the pad; bloom only on sun, wet glints, thruster cores.

### D. Unreal open-world RPG street after rain

- **Hero:** player character and mount; **layer:** wet leather, lacquered shield, wet roof tiles.
- **Actor:** Control Rig foot/hand IK, Anim Dynamics for cloth/straps, Chaos Cloth for coat/leather panels; mount IK.
- **Ground:** Nanite Tessellation or high-density meshes for cobbles/cracks; ridged kerbs and cart ruts with matching collision; camera/character nudge on ridge crossings.
- **Instances:** 40,000 crowd/grass/foliage via HISM/PCG/Mass; per-instance custom data drives height, palette, wind phase; Nanite Foliage where available.
- **Atmosphere:** Volumetric Cloud + SkyAtmosphere + volumetric fog; match Exposure/luminance before the storm.
- **Shadows:** VSM + Source Angle + SSAO/DFAO + Capsule Shadows + Lumen; feet and hooves grounded.
- **Wet surface:** Lumen Reflections for general wet surfaces, Planar Reflection actor for the hero street, animated ripple normals, lanterns/braziers reflected.
- **Spray:** Niagara hoof/horse spray and low mist, velocity-stretched sprites, backlit by the low sun.
- **Final light:** sun low down the street; Post Process Bloom thresholded high, locked exposure, darks protected.

## 2D and 2.5D games

"Photoreal" for a 2D game means physically coherent light, material response, depth, and motion—not abandoning the art style. Keep the palette and sprite identity, then translate:

| Pass | 2D / 2.5D adaptation |
|---|---|
| 1 Lofting | Redraw key silhouettes with continuous curves; split character/props into layered parts; avoid jagged outline steps; keep pixel-art crispness if that is the style. |
| 2 Clearcoat | Use normal-mapped 2D lit shaders; add a subtle specular/clearcoat layer on metal, wet leather, glass, and visors; keep base sprite colours. |
| 3 Rigging | Use 2D skeletal animation (Spine/DragonBones/Godot Skeleton2D/Unity 2D Animation); IK for planted feet/hands; mesh-deformed cloth/coat/cape with secondary bones. |
| 4 Displacement | Parallax/height layers, normal-mapped ground sprites, foreground debris layers, real screen-space collision for ridged paths; 2.5D can use real 3D ground meshes. |
| 5 Instancing | GPU-instanced 2D sprites/quads or particle-driven crowds with per-instance atlas frame, palette, scale, and phase; thousands of grass/leaves/soldiers. |
| 6 Raymarching | Volumetric light/cloud pass over a 2.5D background or parallax cloud layers with self-shadow approximation; keep mean luminance unchanged. |
| 7 Shadows | Dynamic 2D/3D shadows from a consistent light direction, contact AO blobs, and softness growing with height; nothing floats. |
| 8 Reflections | Mirror the actual rendered scene in 2.5D ground planes or fake planar reflection with sprite/layer copies broken by ripple distortion; puddle masks. |
| 9 Particles | 2D GPU particles with velocity-stretched streaks, ground mist, splash sub-emitters, backlit rim. |
| 10 Bloom | HDR 2D pipeline with thresholded bloom; protect sprite blacks and palette. |

## Choosing the hero and the contact set

- **Hero:** the asset the camera frames during the core loop, the player avatar/vehicle/weapon, or the focal object of the level. If several qualify, rank by screen time and light exposure; do not spread effort evenly across the whole game.
- **Contact set:** every place where the hero touches the world and the eye checks for grounding—wheels, feet, hands, hooves, knee sliders, landing gear, weapon rests, cloth hems. Pass 3 plants them; pass 7 proves they do not hover.
- **Trailing element:** what the hero leaves behind in motion—spray, dust, splashes, thruster wash, footprints, falling leaves. Pass 9 turns it into the backlit hero plume.
- **Emissive accents:** the few saturated light sources that should survive the storm and reflect in the wet ground—red lamps, torches, neon signs, warning beacons, tail lights. Keep them real emitters so pass 8 reflects them and pass 10 can bloom them.
