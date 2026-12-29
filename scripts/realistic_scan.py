#!/usr/bin/env python3
"""Scan a game project and report engine, rendering capabilities, entry points, and cautions.

Usage:
  realistic_scan.py <project-root> [--out report.md] [--json report.json] [--quiet]

Read-only. Uses only the Python standard library. Designed for the /realistic skill.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "dist", "build", "out", ".next", ".nuxt",
    ".cache", ".turbo", "coverage", "Library", "Temp", "Logs", "obj", "obj.local",
    "bin", "Binaries", "Build", "Builds", "Intermediate", "Saved", "DerivedDataCache",
    ".godot", ".import", ".vs", ".idea", ".vscode", "__pycache__", ".venv", "venv",
    "target", ".gradle", "Pods", ".dart_tool", ".tmp",
}
MAX_DEPTH = 6
MAX_FILES = 60000
MAX_READ_BYTES = 300000

PATTERNS = {
    "three": {
        "WebGLRenderer": r"\bWebGLRenderer\b",
        "WebGPURenderer": r"\bWebGPURenderer\b",
        "RenderPipeline": r"\bRenderPipeline\b",
        "PostProcessing (old name)": r"\bPostProcessing\b",
        "EffectComposer": r"\bEffectComposer\b",
        "MeshPhysicalMaterial": r"\bMeshPhysicalMaterial\b",
        "clearcoat": r"\bclearcoat\b",
        "InstancedMesh": r"\bInstancedMesh\b",
        "BatchedMesh": r"\bBatchedMesh\b",
        "SkinnedMesh": r"\bSkinnedMesh\b",
        "CCDIKSolver": r"\bCCDIKSolver\b",
        "Reflector": r"\bReflector\b",
        "SSRPass": r"\bSSRPass\b",
        "ssr() TSL": r"\bssr\s*\(",
        "reflector() TSL": r"\breflector\s*\(",
        "UnrealBloomPass": r"\bUnrealBloomPass\b",
        "bloom() TSL": r"\bbloom\s*\(",
        "PMREMGenerator": r"\bPMREMGenerator\b",
        "displacementMap": r"\bdisplacementMap\b",
        "PCFShadowMap": r"\bPCFShadowMap\b",
        "PCFSoftShadowMap (removed r186+)": r"\bPCFSoftShadowMap\b",
        "SunLight addon": r"\bSunLight\b",
        "CSM": r"\bCSM\b|CSMShadowNode",
        "OutputPass": r"\bOutputPass\b",
        "GPURenderer/TSL import": r"from\s+['\"]three/(webgpu|tsl)['\"]",
    },
    "godot": {
        "WorldEnvironment": r"\bWorldEnvironment\b",
        "Environment resource": r"\bEnvironment\b",
        "glow_enabled": r"\bglow_enabled\b",
        "ssr_enabled": r"\bssr_enabled\b",
        "volumetric_fog_enabled": r"\bvolumetric_fog_enabled\b",
        "FogVolume": r"\bFogVolume\b",
        "Skeleton3D": r"\bSkeleton3D\b",
        "SkeletonModifier3D/IK (4.6+)": r"\b(TwoBoneIK3D|FABRIK3D|CCDIK3D|SkeletonModifier3D|IKModifier3D)\b",
        "SkeletonIK3D (legacy)": r"\bSkeletonIK3D\b",
        "SpringBoneSimulator3D": r"\bSpringBoneSimulator3D\b",
        "SoftBody3D": r"\bSoftBody3D\b",
        "MultiMeshInstance3D": r"\bMultiMeshInstance3D\b",
        "GPUParticles3D": r"\bGPUParticles3D\b",
        "clearcoat_enabled": r"\bclearcoat_enabled\b",
        "light_angular_distance (PCSS)": r"\blight_angular_distance\b",
        "directional_shadow_mode": r"\bdirectional_shadow_mode\b",
        "ReflectionProbe": r"\bReflectionProbe\b",
        "sky shader": r"shader_type\s+sky",
        "particles shader": r"shader_type\s+particles",
        "AreaLight3D (4.7+)": r"\bAreaLight3D\b",
        "CompositorEffect": r"\bCompositorEffect\b",
    },
    "unity": {
        "PlanarReflectionProbe": r"\bPlanarReflectionProbe\b",
        "HDAdditionalLightData": r"\bHDAdditionalLightData\b",
        "VolumetricClouds": r"\bVolumetricClouds\b",
        "VFX Graph": r"\b(VisualEffect|VFXGraph|VFXRenderer)\b",
        "Animation Rigging IK": r"\b(TwoBoneIKConstraint|ChainIKConstraint|RigBuilder|MultiAimConstraint)\b",
        "Cloth": r"\bCloth\b",
        "Indirect instancing": r"\b(DrawMeshInstancedIndirect|RenderMeshIndirect|BatchRendererGroup)\b",
        "URP renderer feature": r"\b(FullScreenPassRendererFeature|ScriptableRendererFeature)\b",
        "Tessellation": r"\bTessellation\b",
        "Volume/Bloom": r"\b(Volume|Bloom)\b",
        "Entities Graphics": r"\b(Entities\.Graphics|GraphicsEntities)\b",
    },
    "unreal": {
        "Lumen GI": r"r\.DynamicGlobalIlluminationMethod\s*=\s*1|DynamicGlobalIlluminationMethod",
        "Lumen Reflections": r"r\.ReflectionMethod\s*=\s*1|ReflectionMethod",
        "Virtual Shadow Maps": r"r\.Shadow\.Virtual\.Enable\s*=\s*1",
        "Nanite": r"r\.Nanite|Nanite",
        "Substrate": r"r\.Substrate|Substrate",
        "Volumetric Cloud": r"r\.VolumetricCloud|VolumetricCloud",
        "Planar Reflection clip plane": r"r\.SupportGlobalClipPlane\s*=\s*1|Support global clip plane",
        "Ray Tracing": r"r\.RayTracing\s*=\s*1|HardwareRayTracing",
        "Niagara": r"Niagara",
        "Control Rig": r"ControlRig|Control Rig",
        "Chaos Cloth": r"ChaosCloth|ClothAsset",
        "PCG": r"\bPCG\b",
        "Mass Crowd": r"MassCrowd|MassEntity",
    },
}

TEXT_EXTS = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".html", ".vue", ".svelte",
    ".gd", ".tscn", ".tres", ".gdshader", ".godot",
    ".cs", ".shader", ".hlsl", ".cginc", ".shadergraph", ".compute",
    ".ini", ".uproject", ".cpp", ".h", ".hpp", ".usf", ".ush", ".json",
}
UNITY_CODE_EXTS = {".cs", ".shader", ".hlsl", ".cginc", ".shadergraph", ".compute", ".asset", ".unity", ".prefab"}
UNREAL_SCAN_EXTS = {".ini", ".uproject", ".cpp", ".h", ".hpp", ".usf", ".ush"}


def read_text(path, limit=MAX_READ_BYTES):
    try:
        if os.path.getsize(path) > 8 * 1024 * 1024:
            return ""
        with open(path, "rb") as f:
            data = f.read(limit)
        if b"\x00" in data[:4096]:
            return ""
        return data.decode("utf-8", errors="ignore")
    except OSError:
        return ""


def collect_files(root):
    files = []
    truncated = False
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        depth = 0 if rel_dir == "." else rel_dir.count(os.sep) + 1
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in IGNORED_DIRS and not d.startswith(".") and not d.startswith("$")
        )
        if depth >= MAX_DEPTH:
            dirnames[:] = []
        for name in sorted(filenames):
            rel = os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")
            files.append(rel)
            if len(files) >= MAX_FILES:
                truncated = True
                return files, truncated
    return files, truncated


def find_patterns(root, files, patterns, exts, limit=350):
    hits = {}
    selected = []
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        if ext not in exts:
            continue
        low = rel.lower()
        if ext in (".json", ".ini", ".godot", ".uproject") and not any(
            k in low for k in ("package.json", "manifest.json", "project.godot", "default", ".uproject")
        ):
            continue
        selected.append(rel)
    # Prioritise likely rendering files.
    def score(rel):
        low = rel.lower()
        s = 0
        for k in ("render", "scene", "world", "weather", "light", "shader", "material", "post", "sky", "wet", "cloud", "particle", "main", "game", "player", "vehicle", "camera"):
            if k in low:
                s += 2
        return (-s, rel)
    selected.sort(key=score)
    for rel in selected[:limit]:
        text = read_text(os.path.join(root, rel))
        if not text:
            continue
        for name, pat in patterns.items():
            if name in hits:
                continue
            if re.search(pat, text):
                hits[name] = rel
    return hits


def safe_json(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def detect_three(root, files):
    evidence = []
    score = 0
    pkg = safe_json(os.path.join(root, "package.json"))
    deps = {}
    scripts = {}
    version = ""
    if isinstance(pkg, dict):
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            if isinstance(pkg.get(key), dict):
                deps.update(pkg[key])
        scripts = pkg.get("scripts", {}) if isinstance(pkg.get("scripts"), dict) else {}
        version = str(deps.get("three", "")).lstrip("^~=v")
        if "three" in deps:
            score += 6
            evidence.append("package.json depends on three %s" % deps["three"])
        for d in ("@react-three/fiber", "@react-three/drei", "postprocessing", "@react-three/postprocessing"):
            if d in deps:
                score += 2
                evidence.append("package.json depends on %s %s" % (d, deps[d]))
        if isinstance(pkg.get("main"), str):
            evidence.append("package.json main: %s" % pkg["main"])
    js_files = [f for f in files if os.path.splitext(f)[1].lower() in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}]
    three_imports = []
    for rel in js_files[:500]:
        text = read_text(os.path.join(root, rel), 120000)
        if re.search(r"from\s+['\"]three(?:/|['\"])|require\(\s*['\"]three(?:/|['\"])", text):
            three_imports.append(rel)
            if len(three_imports) >= 6:
                break
    if three_imports:
        score += 5
        evidence.append("Three.js imports in: %s" % ", ".join(three_imports[:4]))
    if "three" in deps and not three_imports:
        evidence.append("No direct three import found in scanned JS/TS files (library or generated project?)")
    if score == 0:
        return None
    hits = find_patterns(root, files, PATTERNS["three"], {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".html"})
    caps = {k: {"present": True, "evidence": v} for k, v in hits.items()}
    caps["three_version"] = {"present": bool(version), "evidence": version or "unknown"}
    caps["react_three_fiber"] = {"present": "@react-three/fiber" in deps, "evidence": deps.get("@react-three/fiber", "")}
    next_reads = []
    if isinstance(pkg, dict):
        next_reads.append("package.json")
    for name in ("WebGLRenderer", "WebGPURenderer", "RenderPipeline", "EffectComposer", "Reflector", "UnrealBloomPass", "SSRPass", "PCFSoftShadowMap (removed r186+)"):
        if name in hits:
            next_reads.append(hits[name])
    next_reads = list(dict.fromkeys(next_reads))[:8]
    cautions = []
    if "PCFSoftShadowMap (removed r186+)" in hits:
        cautions.append("PCFSoftShadowMap was removed in r186 (falls back to PCFShadowMap); replace it and re-tune shadow bias.")
    if "SSRPass" in hits:
        cautions.append("SSRPass/ReflectorForSSRPass were removed in r188; use planar Reflector/custom RT on WebGL or ssr()/reflector() on WebGPU.")
    if "PostProcessing (old name)" in hits and "RenderPipeline" in hits:
        cautions.append("Both PostProcessing and RenderPipeline found; PostProcessing was renamed to RenderPipeline in r183.")
    if version:
        m = re.match(r"0\.(\d+)", version)
        if m:
            rev = int(m.group(1))
            if rev < 183:
                cautions.append("three %s predates r183; some APIs in the adapter differ (check migration notes)." % version)
            elif rev > 188:
                cautions.append("three %s is newer than the adapter's r183-r188 notes; verify APIs against the installed revision." % version)
    return {
        "engine": "three",
        "label": "Three.js",
        "score": score,
        "confidence": "high" if score >= 10 else "medium",
        "evidence": evidence,
        "capabilities": caps,
        "entrypoints": {"package_scripts": scripts, "source_files": three_imports[:5]},
        "next_reads": next_reads,
        "cautions": cautions,
        "suggested_adapter": "references/engines/threejs.md",
    }


def detect_godot(root, files):
    if "project.godot" not in files:
        return None
    text = read_text(os.path.join(root, "project.godot"))
    evidence = ["project.godot found"]
    score = 10
    version = ""
    features = re.search(r"config/features\s*=\s*PackedStringArray\(([^)]*)\)", text)
    if features:
        evidence.append("config/features: %s" % features.group(1))
        mv = re.search(r"\"(\d+\.\d+[^\"]*)\"", features.group(1))
        if mv:
            version = mv.group(1)
    renderer = ""
    mr = re.search(r"renderer/rendering_method\s*=\s*\"([^\"]+)\"", text)
    if mr:
        renderer = mr.group(1)
        evidence.append("rendering_method: %s" % renderer)
    name = re.search(r"config/name\s*=\s*\"([^\"]+)\"", text)
    main_scene = re.search(r"run/main_scene\s*=\s*\"([^\"]+)\"", text)
    if main_scene:
        evidence.append("main scene: %s" % main_scene.group(1))
    if name:
        evidence.append("project name: %s" % name.group(1))
    physics = re.search(r"3d/physics_engine\s*=\s*\"([^\"]+)\"", text)
    if physics:
        evidence.append("3D physics engine: %s" % physics.group(1))
    exts = {".gd", ".tscn", ".tres", ".gdshader", ".godot"}
    hits = find_patterns(root, files, PATTERNS["godot"], exts)
    scenes = [f for f in files if f.endswith(".tscn")]
    scripts = [f for f in files if f.endswith(".gd")]
    caps = {k: {"present": True, "evidence": v} for k, v in hits.items()}
    caps["renderer"] = {"present": bool(renderer), "evidence": renderer or "unknown"}
    caps["version"] = {"present": bool(version), "evidence": version or "unknown"}
    caps["forward_plus"] = {"present": renderer == "forward_plus", "evidence": renderer}
    next_reads = ["project.godot"]
    if main_scene:
        ms = main_scene.group(1).replace("res://", "")
        if ms in files:
            next_reads.append(ms)
    for k in ("WorldEnvironment", "Environment resource", "SkeletonModifier3D/IK (4.6+)", "MultiMeshInstance3D", "GPUParticles3D", "sky shader", "particles shader"):
        if k in hits:
            next_reads.append(hits[k])
    next_reads = list(dict.fromkeys(next_reads))[:8]
    cautions = []
    if renderer and renderer != "forward_plus":
        cautions.append("Renderer is '%s', not forward_plus: SSR, volumetric fog, SDFGI and some glow/lighting features are reduced or unavailable." % renderer)
    if version and version.startswith("4.6"):
        cautions.append("Godot 4.6 changed glow defaults (blend mode Screen) and made volumetric fog brighter; re-tune glow/fog rather than copying old values.")
    if version and re.match(r"4\.[0-3](\D|$)", version):
        cautions.append("Godot %s predates the 4.6 SkeletonModifier3D IK family; use legacy SkeletonIK3D/BoneConstraint3D or upgrade." % version)
    return {
        "engine": "godot",
        "label": "Godot",
        "score": score,
        "confidence": "high",
        "evidence": evidence,
        "capabilities": caps,
        "entrypoints": {"main_scene": main_scene.group(1) if main_scene else "", "scene_count": len(scenes), "script_count": len(scripts), "scenes_sample": scenes[:6], "scripts_sample": scripts[:6]},
        "next_reads": next_reads,
        "cautions": cautions,
        "suggested_adapter": "references/engines/godot.md",
    }


def detect_unity(root, files):
    pv = "ProjectSettings/ProjectVersion.txt"
    if pv not in files and "Assets" not in {f.split("/")[0] for f in files}:
        return None
    evidence = []
    score = 0
    version = ""
    if pv in files:
        score += 8
        text = read_text(os.path.join(root, pv))
        m = re.search(r"m_EditorVersion:\s*(\S+)", text)
        if m:
            version = m.group(1)
            evidence.append("Unity version: %s" % version)
    manifest = safe_json(os.path.join(root, "Packages", "manifest.json"))
    deps = manifest.get("dependencies", {}) if isinstance(manifest, dict) else {}
    pipeline = "built-in"
    if "com.unity.render-pipelines.high-definition" in deps:
        pipeline = "HDRP"
        score += 6
        evidence.append("manifest: HDRP %s" % deps["com.unity.render-pipelines.high-definition"])
    elif "com.unity.render-pipelines.universal" in deps:
        pipeline = "URP"
        score += 5
        evidence.append("manifest: URP %s" % deps["com.unity.render-pipelines.universal"])
    elif deps:
        evidence.append("No HDRP/URP package in manifest (built-in pipeline or packages resolved elsewhere).")
    packages = {}
    for p in ("com.unity.visualeffectgraph", "com.unity.animation.rigging", "com.unity.cinemachine", "com.unity.splines", "com.unity.entities.graphics", "com.unity.entities", "com.unity.render-pipelines.core"):
        if p in deps:
            packages[p] = deps[p]
            evidence.append("package: %s %s" % (p, deps[p]))
    if score == 0:
        score = 3
        evidence.append("Assets/ folder found")
    code_files = [f for f in files if os.path.splitext(f)[1].lower() in UNITY_CODE_EXTS and f.startswith("Assets/")]
    hits = find_patterns(root, files, PATTERNS["unity"], UNITY_CODE_EXTS, limit=250)
    scenes = [f for f in files if f.endswith(".unity") and f.startswith("Assets/")]
    pipeline_assets = [f for f in files if f.startswith("Assets/") and f.endswith(".asset") and any(k in f.lower() for k in ("hdrp", "urp", "renderpipeline", "renderer"))]
    caps = {k: {"present": True, "evidence": v} for k, v in hits.items()}
    caps["pipeline"] = {"present": True, "evidence": pipeline}
    caps["version"] = {"present": bool(version), "evidence": version or "unknown"}
    caps["packages"] = {"present": bool(packages), "evidence": ", ".join("%s@%s" % (k.replace("com.unity.", ""), v) for k, v in packages.items())}
    next_reads = []
    for f in ("Packages/manifest.json", "ProjectSettings/ProjectVersion.txt", "ProjectSettings/GraphicsSettings.asset", "ProjectSettings/QualitySettings.asset"):
        if f in files:
            next_reads.append(f)
    next_reads += pipeline_assets[:2]
    for k in ("PlanarReflectionProbe", "VolumetricClouds", "VFX Graph", "Indirect instancing"):
        if k in hits:
            next_reads.append(hits[k])
    next_reads = list(dict.fromkeys(next_reads))[:8]
    cautions = []
    if pipeline == "built-in":
        cautions.append("No HDRP/URP detected. The adapters target HDRP/URP; use the generic adapter or plan a pipeline upgrade.")
    if pipeline == "URP":
        cautions.append("URP has no built-in planar reflection or HDRP volumetric clouds/tessellation; use custom planar RT, fullscreen raymarch feature, and dense meshes.")
    if pipeline == "HDRP":
        cautions.append("HDRP planar reflection requires the 'Support global clip plane for Planar Reflections' setting; changing it needs an editor restart.")
    if "com.unity.cinemachine" in deps:
        cautions.append("Cinemachine is installed: namespace/API differ between 2.x (Cinemachine) and 3.x (Unity.Cinemachine); check the package version.")
    return {
        "engine": "unity",
        "label": "Unity %s" % pipeline if pipeline != "built-in" else "Unity (built-in)",
        "score": score,
        "confidence": "high" if score >= 8 else "medium",
        "evidence": evidence,
        "capabilities": caps,
        "entrypoints": {"pipeline": pipeline, "scene_count": len(scenes), "scenes_sample": scenes[:6], "script_count": len(code_files), "pipeline_assets": pipeline_assets[:4]},
        "next_reads": next_reads,
        "cautions": cautions,
        "suggested_adapter": "references/engines/unity.md",
    }


def detect_unreal(root, files):
    uprojects = [f for f in files if f.endswith(".uproject") and "/" not in f]
    if not uprojects:
        return None
    up = uprojects[0]
    data = safe_json(os.path.join(root, up)) or {}
    evidence = ["%s found" % up]
    score = 10
    assoc = data.get("EngineAssociation", "")
    if assoc:
        evidence.append("EngineAssociation: %s" % assoc)
    plugins = []
    for p in data.get("Plugins", []) if isinstance(data.get("Plugins"), list) else []:
        if isinstance(p, dict) and p.get("Name") and p.get("Enabled", True):
            plugins.append(p["Name"])
    if plugins:
        evidence.append("enabled plugins: %s" % ", ".join(plugins[:12]))
    modules = []
    for m in data.get("Modules", []) if isinstance(data.get("Modules"), list) else []:
        if isinstance(m, dict) and m.get("Name"):
            modules.append(m["Name"])
    ini_paths = [f for f in files if f.startswith("Config/") and f.endswith(".ini")]
    hits = find_patterns(root, files, PATTERNS["unreal"], UNREAL_SCAN_EXTS, limit=120)
    # Plugins also count as capabilities.
    plugin_map = {
        "Niagara": "Niagara", "ChaosCloth": "Chaos Cloth", "ControlRig": "Control Rig",
        "PCG": "PCG", "Water": "Water", "PythonScriptPlugin": "Python editor scripting",
        "MovieRenderPipeline": "Movie Render Queue", "Substrate": "Substrate",
    }
    for p in plugins:
        for key, label in plugin_map.items():
            if p == key and label not in hits:
                hits[label] = "%s (plugin)" % up
    maps = [f for f in files if f.endswith(".umap")]
    assets = [f for f in files if f.endswith(".uasset")]
    source_files = [f for f in files if f.startswith("Source/") and os.path.splitext(f)[1].lower() in {".cpp", ".h", ".hpp"}]
    caps = {k: {"present": True, "evidence": v} for k, v in hits.items()}
    caps["engine_association"] = {"present": bool(assoc), "evidence": assoc or "unknown"}
    caps["plugins"] = {"present": bool(plugins), "evidence": ", ".join(plugins[:20])}
    caps["content"] = {"present": bool(assets or maps), "evidence": "%d uasset, %d umap" % (len(assets), len(maps))}
    next_reads = [up]
    for f in ("Config/DefaultEngine.ini", "Config/DefaultScalability.ini", "Config/DefaultGame.ini"):
        if f in files:
            next_reads.append(f)
    next_reads += maps[:3]
    next_reads = list(dict.fromkeys(next_reads))[:8]
    cautions = []
    if not source_files and not modules:
        cautions.append("No Source/ code or modules found (content/Blueprint-only project): many passes need editor assets; plan manual steps or Python editor scripting.")
    if "Lumen GI" not in hits and "Lumen Reflections" not in hits:
        cautions.append("Lumen flags not found in scanned configs; confirm Project Settings > Rendering (Dynamic Global Illumination/Reflections).")
    if "Virtual Shadow Maps" not in hits:
        cautions.append("Virtual Shadow Maps flag not found; confirm r.Shadow.Virtual.Enable and Nanite shadow settings.")
    if assoc and not re.match(r"5\.[4-7]", assoc):
        cautions.append("EngineAssociation is '%s' (or a GUID/source build); the adapter targets 5.4-5.7—verify feature availability." % assoc)
    return {
        "engine": "unreal",
        "label": "Unreal Engine 5",
        "score": score,
        "confidence": "high",
        "evidence": evidence,
        "capabilities": caps,
        "entrypoints": {"uproject": up, "modules": modules, "map_count": len(maps), "maps_sample": maps[:6], "asset_count": len(assets), "source_file_count": len(source_files), "config_files": ini_paths[:6]},
        "next_reads": next_reads,
        "cautions": cautions,
        "suggested_adapter": "references/engines/unreal.md",
    }


def detect_other(root, files):
    found = []
    pkg = safe_json(os.path.join(root, "package.json"))
    deps = {}
    if isinstance(pkg, dict):
        for key in ("dependencies", "devDependencies"):
            if isinstance(pkg.get(key), dict):
                deps.update(pkg[key])
    for dep, label in (("@babylonjs/core", "Babylon.js"), ("playcanvas", "PlayCanvas"), ("phaser", "Phaser (2D)"), ("pixi.js", "PixiJS (2D)"), ("excalibur", "Excalibur")):
        if dep in deps:
            found.append(label)
    if "Cargo.toml" in files:
        text = read_text(os.path.join(root, "Cargo.toml"))
        if "bevy" in text.lower():
            found.append("Bevy")
    for f in files:
        low = f.lower()
        if low.endswith(".csproj"):
            text = read_text(os.path.join(root, f))
            if "MonoGame" in text:
                found.append("MonoGame")
            if "Stride" in text:
                found.append("Stride")
        if low == "conf.lua" or low.endswith("/main.lua"):
            if "love" in read_text(os.path.join(root, f)).lower() and "LÖVE" not in found:
                found.append("LÖVE")
    shaders = [f for f in files if os.path.splitext(f)[1].lower() in {".glsl", ".wgsl", ".hlsl", ".frag", ".vert", ".comp"}]
    return {"detected": sorted(set(found)), "shader_files": shaders[:10], "shader_count": len(shaders)}


def scan(root):
    root = Path(root).resolve()
    files, truncated = collect_files(root)
    candidates = []
    for fn in (detect_three, detect_godot, detect_unity, detect_unreal):
        try:
            res = fn(root, files)
        except Exception as exc:  # keep scanning even if one detector hits odd data
            res = None
        if res:
            candidates.append(res)
    candidates.sort(key=lambda c: (-c["score"], c["engine"]))
    other = detect_other(root, files)
    top = candidates[0] if candidates else None
    primary = top["engine"] if top else ("unknown")
    confidence = top["confidence"] if top else ("low")
    # If two strong engines are present, lower confidence and warn.
    if len(candidates) > 1 and candidates[1]["score"] >= max(6, candidates[0]["score"] - 2):
        confidence = "ambiguous"
    ext_counts = {}
    for f in files:
        ext = os.path.splitext(f)[1].lower() or "(none)"
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    top_exts = sorted(ext_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    suggested = []
    if top:
        suggested.append("Read %s and the Pass 1-10 sections relevant to the active tier." % top["suggested_adapter"])
        scripts = top.get("entrypoints", {}).get("package_scripts") if isinstance(top.get("entrypoints"), dict) else None
        if isinstance(scripts, dict) and scripts:
            for name in ("dev", "start", "build", "preview", "test"):
                if name in scripts:
                    suggested.append("package.json script '%s': %s" % (name, scripts[name]))
    else:
        suggested.append("No supported engine detected. Read references/engines/generic.md and references/engine-matrix.md; ask the user for the engine/project root if it is not a game project.")
    if other["detected"]:
        suggested.append("Other framework(s) detected (%s): use the generic adapter." % ", ".join(other["detected"]))
    result = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "root": str(root),
        "primary_engine": primary,
        "confidence": confidence,
        "candidates": candidates,
        "other_frameworks": other,
        "file_stats": {"scanned_files": len(files), "truncated": truncated, "top_extensions": [{"ext": e, "count": c} for e, c in top_exts]},
        "suggested_commands": suggested,
    }
    return result


def render_markdown(result):
    lines = []
    lines.append("# /realistic Project Scan")
    lines.append("")
    lines.append("- Root: `%s`" % result["root"])
    lines.append("- Generated: %s" % result["generated_at"])
    lines.append("- Primary engine: **%s** (confidence: %s)" % (result["primary_engine"], result["confidence"]))
    lines.append("- Files scanned: %d%s" % (result["file_stats"]["scanned_files"], " (truncated)" if result["file_stats"]["truncated"] else ""))
    lines.append("")
    cands = result["candidates"]
    if not cands:
        lines.append("## Result")
        lines.append("")
        lines.append("No supported engine marker was found (no Three.js package, `project.godot`, Unity project, or `.uproject`). Confirm the game root, or proceed with `references/engines/generic.md`.")
        lines.append("")
    else:
        if len(cands) > 1:
            lines.append("## Engine candidates")
            lines.append("")
            lines.append("| Engine | Score | Confidence | Adapter |")
            lines.append("|---|---:|---|---|")
            for c in cands:
                lines.append("| %s | %d | %s | `%s` |" % (c["label"], c["score"], c["confidence"], c["suggested_adapter"]))
            lines.append("")
            lines.append("More than one engine is present. Confirm which one renders the game before editing; if both matter, treat the secondary engine as a separate project.")
            lines.append("")
        top = cands[0]
        lines.append("## Primary engine: %s" % top["label"])
        lines.append("")
        lines.append("Adapter: `%s`" % top["suggested_adapter"])
        lines.append("")
        lines.append("### Evidence")
        lines.append("")
        for e in top["evidence"]:
            lines.append("- %s" % e)
        lines.append("")
        lines.append("### Capabilities detected")
        lines.append("")
        lines.append("| Capability | Present | Evidence |")
        lines.append("|---|---|---|")
        for name, info in sorted(top["capabilities"].items()):
            ev = str(info.get("evidence", "")).replace("|", "\\|")
            lines.append("| %s | %s | %s |" % (name, "yes" if info.get("present") else "no", ev[:120]))
        lines.append("")
        lines.append("### Entry points")
        lines.append("")
        for k, v in top["entrypoints"].items():
            if isinstance(v, list):
                v = ", ".join(v[:8]) if v else "(none)"
            elif isinstance(v, dict):
                v = ", ".join("%s: %s" % (a, b) for a, b in v.items()) or "(none)"
            lines.append("- **%s:** %s" % (k, v))
        lines.append("")
        if top["next_reads"]:
            lines.append("### Next reads")
            lines.append("")
            for f in top["next_reads"]:
                lines.append("- `%s`" % f)
            lines.append("")
        if top["cautions"]:
            lines.append("### Cautions")
            lines.append("")
            for c in top["cautions"]:
                lines.append("- %s" % c)
            lines.append("")
        # Secondary candidates details, briefly.
        for c in cands[1:]:
            lines.append("### Other candidate: %s (score %d)" % (c["label"], c["score"]))
            lines.append("")
            for e in c["evidence"][:5]:
                lines.append("- %s" % e)
            lines.append("")
    if result["other_frameworks"]["detected"] or result["other_frameworks"]["shader_count"]:
        lines.append("## Other frameworks / custom shaders")
        lines.append("")
        if result["other_frameworks"]["detected"]:
            lines.append("- Detected: %s" % ", ".join(result["other_frameworks"]["detected"]))
        if result["other_frameworks"]["shader_count"]:
            lines.append("- Custom shader files: %d (e.g. %s)" % (result["other_frameworks"]["shader_count"], ", ".join(result["other_frameworks"]["shader_files"][:5])))
        lines.append("")
    lines.append("## Suggested next steps")
    lines.append("")
    for s in result["suggested_commands"]:
        lines.append("- %s" % s)
    lines.append("- Create the pass ledger: `python <skill-dir>/scripts/pass_ledger.py init <game-root>/realistic-ledger.md --engine \"%s\" --subject \"<hero subject>\"`" % result["primary_engine"])
    lines.append("- Capture a baseline from a repeatable hero camera before editing.")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scan a game project for the /realistic skill.")
    parser.add_argument("root", help="Game project root directory.")
    parser.add_argument("--out", default="", help="Write a Markdown report to this path.")
    parser.add_argument("--json", dest="json_out", default="", help="Write machine-readable JSON to this path.")
    parser.add_argument("--quiet", action="store_true", help="Do not print the Markdown report to stdout.")
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.exists() or not root.is_dir():
        print("Error: project root not found or not a directory: %s" % root, file=sys.stderr)
        return 2
    result = scan(root)
    md = render_markdown(result)

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(md + "\n")
    if args.json_out:
        jout = Path(args.json_out)
        jout.parent.mkdir(parents=True, exist_ok=True)
        with open(jout, "w", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
    if not args.quiet and not args.out:
        print(md)
    elif not args.quiet:
        print("Primary engine: %s (confidence: %s)" % (result["primary_engine"], result["confidence"]))
        print("Markdown: %s" % args.out)
        if args.json_out:
            print("JSON: %s" % args.json_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
