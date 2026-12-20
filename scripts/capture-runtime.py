#!/usr/bin/env python3
"""Capture selected reproducibility fields without credentials or host identifiers."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def capture():
    result = {}
    path = Path.home() / '.omlx/settings.json'
    if path.exists():
        data = json.loads(path.read_text())
        fields = {
            'server': ['burst_decode_mode', 'preserve_mid_system_cache', 'qwen4_gdn_decode_wide_proj', 'gpu_keep_warm_interval'],
            'memory': ['prefill_memory_guard', 'memory_guard_tier', 'memory_guard_custom_ceiling_gb', 'soft_threshold', 'hard_threshold', 'prefill_safe_zone_ratio'],
            'cache': ['enabled', 'hot_cache_only', 'gdn_ssd_split_enabled', 'gdn_snapshot_storage', 'gdn_ssd_pending_max_size', 'gdn_sidecar_precision', 'ssd_cache_max_size', 'hot_cache_max_size', 'hot_cache_write_through', 'initial_cache_blocks'],
            'scheduler': ['max_concurrent_requests', 'chunked_prefill', 'prefill_priority', 'decode_fairness'],
        }
        result['serving_settings'] = {group: {k: data[group][k] for k in keys if k in data.get(group, {})} for group, keys in fields.items()}
    try:
        executable = shutil.which('omlx')
        if executable:
            shebang = Path(executable).read_text().splitlines()[0]
            python = shebang[2:] if shebang.startswith('#!/') else None
            if python and Path(python).is_file():
                script = 'import importlib.metadata as m,json; print(json.dumps({x:m.version(x) for x in ["omlx","mlx","mlx-lm","mlx-vlm"]}))'
                result['packages'] = json.loads(subprocess.check_output([python, '-c', script], text=True, timeout=15))
    except Exception as exc:
        result['package_capture_error'] = str(exc)
    files = sorted({*ROOT.glob('scripts/*.py'), *ROOT.glob('scripts/*.sh'), *ROOT.glob('copilot-proxy/*.py'), *ROOT.glob('config/model-profiles/*.env'), *ROOT.glob('config/*.json'), *ROOT.glob('config/*.agent.md'), *ROOT.glob('experiments/qwen4-35b-a3b/fixture/**/*.py'), ROOT / 'experiments/qwen4-35b-a3b/fixture/README.md'})
    result['implementation_sha256'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    return result


if __name__ == '__main__':
    print(json.dumps(capture(), indent=2))
