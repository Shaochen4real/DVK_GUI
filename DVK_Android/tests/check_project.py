"""Exercise mobile DVK v1 against both real desktop project I/O directions."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from project_io import read_project, write_project


def node(script, *args):
    subprocess.run(["node", "-e", """
        const fs=require('node:fs'), assert=require('node:assert/strict');
        const input=require('./assets/input.js'), projects=require('./assets/project.js');
        (async()=>{""" + script + "})().catch(e=>{ console.error(e);process.exitCode=1; });", *args],
        cwd=ROOT / "DVK_Android", check=True)


def main():
    with TemporaryDirectory() as folder:
        first, desktop, final = [Path(folder) / name for name in ("first.dvk", "desktop.dvk", "final.dvk")]
        node("""
            const files=['R1.csv','R2.csv','lab_field.csv'].map(name=>{
              const text=fs.readFileSync('../examples/'+name,'utf8');
              return new File([text+text.split(/\\r?\\n/).slice(1).join('\\n').replaceAll('S01','S02')],
                name==='lab_field.csv'?'Lab field µT.csv':name);
            });
            const data={samples:await input.load(...files),sources:await projects.capture(files),
              index:1,ranges:[[100,400],[0,500]],filters:['S','4','0.15','0.3']};
            fs.writeFileSync(process.argv[1],await projects.encode(data));
        """,first)
        data, sources, state = read_project(first)
        assert state["selected"] == "S02" and state["inputs"]["labf"] == "Lab field µT.csv"
        assert data["S01"]["S01"].lowerTemp == 100 and data["S02"]["S02"].upperTemp == 500
        assert state["filters"]["rules"] == [["n", ">=", 4], ["beta", "<=", .15], ["frac", ">=", .3]]
        state["styles"]["R1zplot"]["markersize"] = 11
        state["zoom"] = .6
        state["filters"]["rules"].append(["scat","=",1])
        state["filters"]["view"] = "Failed"
        write_project(desktop, sources, state)
        node("""
            const data=await projects.open(new File([fs.readFileSync(process.argv[1])],'desktop.dvk'));
            assert.deepEqual(data.filters,['S','4','0.15','0.3']);
            assert.equal(data.index,1);
            assert.deepEqual(data.ranges,[[100,400],[0,500]]);
            assert.deepEqual(data.warnings,[]);
            assert.deepEqual(data.projectState.filters.rules.at(-1),["scat","=",1]);
            data.index=0; data.ranges[1]=[100,400]; data.filters[1]='5';
            fs.writeFileSync(process.argv[2],await projects.encode(JSON.parse(JSON.stringify(data))));
        """,desktop,final)
        data2, sources2, state2 = read_project(final)
        assert state2["selected"] == "S01"
        assert data2["S02"]["S02"].lowerTemp == 100 and data2["S02"]["S02"].upperTemp == 400
        assert state2["styles"] == state["styles"] and state2["zoom"] == .6
        assert state2["filters"]["view"] == "Failed"
        assert ["scat","=",1] in state2["filters"]["rules"] and ["n",">=",5] in state2["filters"]["rules"]
        for role, path in sources.files.items():
            assert sources2.files[role].read_bytes() == path.read_bytes()
        print("Mobile → desktop → mobile → desktop project round trip passed")


if __name__ == "__main__":
    main()
