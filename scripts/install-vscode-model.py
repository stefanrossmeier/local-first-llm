#!/usr/bin/env python3
"""Merge a repository model provider into VS Code while preserving other providers."""
import argparse
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path


def merge(providers, provider):
    if not isinstance(providers, list):
        raise ValueError('VS Code language model configuration must be a JSON array')
    result = list(providers)
    matches = [i for i, p in enumerate(result) if p.get('name') == provider['name']]
    if len(matches) > 1:
        raise ValueError('Duplicate provider names; resolve before installing')
    if matches:
        result[matches[0]] = provider
    else:
        result.append(provider)
    return result


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, default=Path.home() / 'Library/Application Support/Code/User/chatLanguageModels.json')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--provider', type=Path, default=root / 'config/chatLanguageModels.provider.qwen4-35b-a3b.json')
    parser.add_argument('--agent-source', type=Path, default=root / 'config/local-qwen4.agent.md')
    parser.add_argument('--install-agent', action='store_true', help='Install the user agent')
    parser.add_argument('--agent-target', type=Path, default=Path.home() / '.copilot/agents/local-qwen4.agent.md')
    parser.add_argument('--check', action='store_true', help='Print planned provider without writing')
    args = parser.parse_args()
    provider = json.loads(args.provider.read_text())
    provider['models'][0]['url'] = f'http://{args.host}:{args.port}/v1/chat/completions'
    # Refuse JSONC instead of dropping comments or silently replacing user data.
    providers = json.loads(args.target.read_text()) if args.target.exists() else []
    result = merge(providers, provider)
    if args.check:
        print(json.dumps(provider, indent=2))
        if args.install_agent:
            print(f'Agent target: {args.agent_target}')
            print(args.agent_source.read_text())
        return
    args.target.parent.mkdir(parents=True, exist_ok=True)
    if args.target.exists():
        backup = args.target.with_name(args.target.name + datetime.now(timezone.utc).strftime('.%Y%m%dT%H%M%S.%fZ.bak'))
        shutil.copy2(args.target, backup)
        print(f'Backup: {backup}')
    temporary = args.target.with_name(args.target.name + '.tmp')
    temporary.write_text(json.dumps(result, indent=2) + '\n')
    os.replace(temporary, args.target)
    print(f"Installed {provider['models'][0]['name']} in {args.target}")
    print('Select this model in Copilot Chat and choose Low thinking effort.')
    if args.install_agent:
        args.agent_target.parent.mkdir(parents=True, exist_ok=True)
        content = args.agent_source.read_text()
        if args.agent_target.exists() and args.agent_target.read_text() != content:
            backup = args.agent_target.with_name(args.agent_target.name + datetime.now(timezone.utc).strftime('.%Y%m%dT%H%M%S.%fZ.bak'))
            shutil.copy2(args.agent_target, backup)
            print(f'Agent backup: {backup}')
        temporary = args.agent_target.with_name(args.agent_target.name + '.tmp')
        temporary.write_text(content)
        os.replace(temporary, args.agent_target)
        print(f'Installed agent: {args.agent_target}')


if __name__ == '__main__':
    main()
