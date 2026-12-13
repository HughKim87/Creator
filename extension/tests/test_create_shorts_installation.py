"""Check the published Creator package without touching personal installations."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EXT = Path(__file__).resolve().parents[1]
TOOL = EXT / 'skills/install-extension-skills/current/scripts/manage_extension_skills.py'


COMMON = {'create-shorts', 'game-ranking-kr', 'korean-game-research',
          'youtube-channel-coach', 'youtube-timestamp-hashtag'}


class CreatorInstallationTests(unittest.TestCase):
    def run_tool(self, agent, *args):
        return json.loads(subprocess.check_output([sys.executable, '-B', TOOL, '--agent', agent, *args]))

    def test_install_current_and_preserve_edits(self):
        for agent in ('codex', 'claude'):
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / 'personal'
                args = ['--target-root', target]
                plan = self.run_tool(agent, *args)
                self.assertEqual([s['name'] for s in plan['skills']], sorted(COMMON))
                self.assertFalse(target.exists())
                result = self.run_tool(agent, *args, '--apply', '--plan-id', plan['plan_id'])
                self.assertFalse(result['blocked'])
                self.assertEqual({item['action'] for item in result['state']['skills']}, {'current'})
                for name in COMMON:
                    installed = target / name
                    self.assertEqual((installed / 'SKILL.md').read_bytes(),
                                     (EXT / 'skills' / name / 'current/SKILL.md').read_bytes())
                    self.assertEqual((installed / 'agents/openai.yaml').exists(), agent == 'codex')
                self.check_tools(target)
                dest = target / 'create-shorts'
                receipt = json.loads((dest / '.agent-core-install.json').read_bytes())
                self.assertEqual(receipt['provider'], 'extension-creator')
                if agent == 'codex':
                    native = EXT.parent / '.agents/skills/create-shorts'
                    for key in receipt['files']:
                        self.assertEqual((native / key).read_bytes(), (dest / key).read_bytes(), key)
                (dest / 'SKILL.md').write_bytes(b'local edit')
                self.assertEqual(self.run_tool(agent, *args)['skills'][0]['action'], 'conflict')
                self.assertEqual((dest / 'SKILL.md').read_bytes(), b'local edit')

    def check_tools(self, target):
        import runpy
        rank = runpy.run_path(str(target / 'game-ranking-kr/scripts/rank.py'))['rank']
        row = dict(game='A', peak=100, mean=10, anchor_mean=20, first=10, last=20,
                   viewers=100, channels=2, period='day', snapshot='now', window='quarter', anchor='X')
        self.assertEqual([x['score'] for x in rank([row, dict(row, game='B')])['ranked']], [50, 50])
        with self.assertRaises(ValueError):
            rank([row, dict(row, game='B', period='week')])
        compare = runpy.run_path(str(target / 'korean-game-research/scripts/compare.py'))['compare']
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
                                        for name in COMMON for p in (skills / name / 'source').rglob('*') if p.is_file()})
        for rel, expected in manifest.items():
            self.assertEqual(hashlib.sha256((EXT / rel).read_bytes()).hexdigest(), expected)
        for agent in ('codex', 'claude'):
            catalog = self.run_tool(agent, '--catalog')
            self.assertEqual(catalog['provider'], 'extension-creator')
            self.assertEqual({s['name']: s['scope'] for s in catalog['skills']},
                             {**dict.fromkeys(COMMON, 'common'), 'install-extension-skills': 'project'})
            for item in catalog['skills']:
                folder = skills / item['name']
                self.assertIn('current/SKILL.md', (folder / 'WORKFLOW.md').read_text(encoding='utf-8'))
                self.assertTrue((EXT / item['procedure']).is_file())
                self.assertTrue((folder / agent / 'SKILL.md.in').is_file())
                self.assertTrue(item['implicit_allowed'])
