"""Build a deterministic plugin ZIP from tracked files and test its contents."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,zipfile
import yaml

repo=Path(__file__).resolve().parents[1]
root=repo/'plugins/skydive'
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
paths=sorted(subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().strip('\0').split('\0'))
manifest=json.loads((root/'plugin.json').read_bytes())
overlay=json.loads((root/'.codex-plugin/plugin.json').read_bytes())
assert manifest['version']==overlay['version']=='7.5.0'
assert manifest['name']==overlay['name']=='skydive'
ui=manifest['extensions']['com.openai']['interface']
assert ui==overlay['interface']
kit=root/'skills/skydive'
agent=yaml.safe_load((kit/'agents/openai.yaml').read_bytes())
assert agent['interface']['short_description']==ui['shortDescription']
assert agent['interface']['default_prompt']==ui['defaultPrompt'][0]
skill=(kit/'SKILL.md').read_text(encoding='utf-8')
assert yaml.safe_load(skill.split('---',2)[1])['name']=='skydive'
for doc in [kit/'SKILL.md',kit/'references/clinical74.md',kit/'references/computer74.md']:
    for link in re.findall(r'\]\(([^)]+)\)',doc.read_text(encoding='utf-8')):
        assert (doc.parent/link).is_file(),link
target=out/'Skydive-7.5.0.zip'
with zipfile.ZipFile(target,'w') as z:
    for p in paths:
        f=root/p
        assert f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root)
        assert not f.suffix.lower() in {'.pyc','.sqlite','.log','.lnk','.zip','.exe','.env'}
        z.writestr(zipfile.ZipInfo(p),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None and sorted(z.namelist())==paths
    assert all(z.read(p)==(root/p).read_bytes() for p in paths)
digest=hashlib.sha256(target.read_bytes()).hexdigest()
(out/'SHA256SUMS.txt').write_bytes(f'{digest}  {target.name}\n'.encode())
print(len(paths),'files',digest)
