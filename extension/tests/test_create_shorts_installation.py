"""Check the published Creator package without touching personal installations."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

EXT = Path(__file__).resolve().parents[1]
TOOL = EXT / 'skills/install-extension-skills/current/scripts/manage_extension_skills.py'


PROJECT = {'create-shorts', 'game-ranking-kr', 'korean-game-research',
          'youtube-channel-coach', 'youtube-timestamp-hashtag'}


def isolated_project(directory):
    project = Path(directory) / 'project'
    ext = project / 'extension'
    shutil.copytree(EXT / 'skills', ext / 'skills')
    (project / 'PROJECT_RULES.md').write_text('test project', encoding='utf-8')
    for rel in ('skills/INSTALLATION.json', 'skills/install-common-skills/current/scripts/manage_common_skills.py'):
        dest = project / 'core' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(EXT.parent / 'core' / rel, dest)
    return ext


class CreatorInstallationTests(unittest.TestCase):
    def run_tool(self, agent, *args):
        return json.loads(subprocess.check_output([sys.executable, '-B', TOOL, '--agent', agent, *args]))

    def test_install_current_and_preserve_edits(self):
        for agent, folder in [('codex', '.agents'), ('claude', '.claude')]:
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as tmp:
                ext = isolated_project(tmp)
                target = ext.parent / folder / 'skills'
                tool = ext / TOOL.relative_to(EXT)
                cmd = [sys.executable, '-B', tool, '--agent', agent]
                def run(*args, status=0):
                    proc = subprocess.run([*cmd, *args], capture_output=True)
                    self.assertEqual(proc.returncode, status, proc.stdout + proc.stderr)
                    return json.loads(proc.stdout) if proc.stdout else {}
                for bad in (Path(tmp) / 'personal', Path(tmp) / 'other' / folder / 'skills'):
                    run('--target-root', bad, status=2)
                    self.assertFalse(bad.exists())
                run('--skill', 'install-extension-skills', status=2)
                native = PROJECT - {'game-ranking-kr'} if agent == 'codex' else set()
                for name in native:
                    shutil.copytree(EXT.parent / '.agents/skills' / name, target / name)
                plan = run()
                self.assertEqual({s['name'] for s in plan['skills']}, PROJECT)
                self.assertFalse((target / 'game-ranking-kr').exists())
                result = run('--apply', '--plan-id', plan['plan_id'])
                self.assertFalse(result['blocked'])
                for row in result['state']['skills']:
                    name = row['name']
                    installed = target / name
                    self.assertEqual(row['action'], 'native' if name in native else 'current')
                    if name in native:
                        self.assertEqual((installed / 'SKILL.md').read_bytes(),
                                         (EXT.parent / '.agents/skills' / name / 'SKILL.md').read_bytes())
                    else:
                        receipt = json.loads((installed / '.agent-core-install.json').read_bytes())
                        self.assertEqual(receipt['provider'], 'extension-creator')
                        self.assertEqual((installed / 'SKILL.md').read_bytes(),
                                         (ext / 'skills' / name / 'current/SKILL.md').read_bytes())
                        self.assertEqual((installed / 'agents/openai.yaml').exists(), agent == 'codex')
                self.check_tools(target, ext)
                edited = target / 'game-ranking-kr/SKILL.md'
                edited.write_bytes(b'local edit')
                self.assertEqual([r['name'] for r in run()['skills'] if r['action'] == 'conflict'],
                                 ['game-ranking-kr'])
                self.assertEqual(edited.read_bytes(), b'local edit')

    def test_native_shorts_matches_published_assets(self):
        entry = json.loads((EXT / 'skills/INSTALLATION.json').read_bytes())['skills']['create-shorts']
        for key, rel in {**entry['files'], **entry['agent_files']['codex']}.items():
            self.assertEqual((EXT.parent / '.agents/skills/create-shorts' / key).read_bytes(),
                             (EXT / rel).read_bytes())

    def check_tools(self, target, ext):
        import runpy
        rank = runpy.run_path(str(target / 'game-ranking-kr/scripts/rank.py'))['rank']
        row = dict(game='A', peak=100, mean=10, anchor_mean=20, first=10, last=20,
                   viewers=100, channels=2, period='day', snapshot='now', window='quarter', anchor='X')
        self.assertEqual([x['score'] for x in rank([row, dict(row, game='B')])['ranked']], [50, 50])
        with self.assertRaises(ValueError):
            rank([row, dict(row, game='B', period='week')])
        script = (ext / 'skills/korean-game-research/current/scripts/compare.py'
                  if target.parent.name == '.agents' else target / 'korean-game-research/scripts/compare.py')
        compare = runpy.run_path(str(script))['compare']
        event = dict(game='A', kind='release', date='2027-01-01', platform='pc')
        data = dict(existing=[event], candidates=[event, dict(event, platform='mobile'),
                    dict(event, date='2027-01-02')], lookup_complete=True)
        self.assertEqual([r['status'] for r in compare(data)], ['conflicting_dates', 'candidate', 'conflicting_dates'])
        data['candidates'] = [event]
        self.assertEqual(next(compare(data))['status'], 'existing')
        data['lookup_complete'] = False
        self.assertEqual(next(compare(data))['status'], 'unchecked')

    def test_installer_is_project_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'personal'
            result = subprocess.run([sys.executable, '-B', TOOL, '--agent', 'codex',
                                     '--skill', 'install-extension-skills',
                                     '--target-root', target], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(target.exists())

    def test_structure_and_invocation(self):
        skills = EXT / 'skills'
        manifest = json.loads((skills / 'SOURCES.json').read_bytes())['files']
        self.assertEqual(set(manifest), {p.relative_to(EXT).as_posix()
                                        for name in PROJECT for p in (skills / name / 'source').rglob('*') if p.is_file()})
        for rel, expected in manifest.items():
            self.assertEqual(hashlib.sha256((EXT / rel).read_bytes()).hexdigest(), expected)
        for agent in ('codex', 'claude'):
            catalog = self.run_tool(agent, '--catalog')
            self.assertEqual(catalog['provider'], 'extension-creator')
            self.assertEqual({s['name']: s['scope'] for s in catalog['skills']},
                             {**dict.fromkeys(PROJECT, 'project'), 'install-extension-skills': 'project'})
            for item in catalog['skills']:
                folder = skills / item['name']
                self.assertIn('current/SKILL.md', (folder / 'WORKFLOW.md').read_text(encoding='utf-8'))
                self.assertTrue((EXT / item['procedure']).is_file())
                self.assertTrue((folder / agent / 'SKILL.md.in').is_file())
                self.assertTrue(item['implicit_allowed'])
