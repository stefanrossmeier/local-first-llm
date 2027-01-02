const fs = require('node:fs/promises');
const path = require('node:path');
const vscode = require('vscode');

const selector = { vendor: 'customendpoint', id: 'Muse-Glimmer-1.5-30B-INT4' };
const agent = 'Local Muse';

async function writeJson(file, value) {
    const temporary = `${file}.tmp`;
    await fs.writeFile(temporary, JSON.stringify(value, null, 2) + '\n');
    await fs.rename(temporary, file);
}

async function setup(manifest) {
    const models = await vscode.lm.selectChatModels(selector);
    if (models.length !== 1 || models[0].id !== selector.id) {
        throw new Error('The local Muse Custom Endpoint model is unavailable.');
    }

    await writeJson(path.join(manifest.out, 'vscode-runtime.json'), {
        version: vscode.version,
        copilot_version: vscode.extensions.getExtension('GitHub.copilot-chat')?.packageJSON.version
            ?? vscode.extensions.getExtension('GitHub.copilot')?.packageJSON.version,
        model: models[0].id,
        vendor: models[0].vendor,
        chat_target: 'Local',
        chat_agent: agent,
    });

    for (const [task, query] of Object.entries(manifest.prompts)) {
        const directory = path.join(manifest.out, task);
        await fs.mkdir(directory);
        await vscode.commands.executeCommand('workbench.action.chat.open');
        if (task !== 'repair') {
            await vscode.commands.executeCommand('workbench.action.chat.newLocalChat');
        }

        // The Local harness discovers workspace agent files asynchronously.
        await new Promise(resolve => setTimeout(resolve, 2000));
        const started = Date.now();
        await writeJson(path.join(directory, 'start.json'), {
            task, armed_unix_s: started / 1000,
        });
        const response = await vscode.commands.executeCommand('workbench.action.chat.open', {
            mode: agent,
            modelSelector: selector,
            toolsInclude: ['read', 'search', 'edit'],
            query,
            blockOnResponse: true,
        });
        const ended = Date.now();
        const completed = Boolean(response) && !response?.errorDetails && response?.type !== 'confirmation';
        if (completed && task === 'repair') {
            await vscode.workspace.saveAll();
        }
        await writeJson(path.join(directory, 'editor-completion.json'), {
            outcome: completed ? 'completed' : 'failed',
            ui_seconds: (ended - started) / 1000,
            ended_unix_s: ended / 1000,
            needs_confirmation: response?.type === 'confirmation',
            error: response?.errorDetails?.message,
        });
        if (!completed) {
            break;
        }
    }
}

async function activate() {
    const folders = vscode.workspace.workspaceFolders;
    if (folders?.length !== 1 || folders[0].uri.scheme !== 'file') {
        return;
    }
    const manifestFile = path.join(folders[0].uri.fsPath, '.muse-editor-run.json');
    let manifest;
    try {
        manifest = JSON.parse(await fs.readFile(manifestFile, 'utf8'));
    } catch (error) {
        if (error.code === 'ENOENT') {
            return;
        }
        throw error;
    }

    const startedFile = path.join(manifest.out, 'vscode-started.json');
    try {
        await fs.writeFile(startedFile, '{}\n', { flag: 'wx' });
    } catch (error) {
        if (error.code === 'EEXIST') {
            return;
        }
        throw error;
    }
    try {
        await setup(manifest);
        await writeJson(path.join(manifest.out, 'vscode-exit.json'), { finished: true });
    } catch (error) {
        await writeJson(path.join(manifest.out, 'vscode-exit.json'), { finished: false, error: error.message });
    }
}
module.exports = { activate };
