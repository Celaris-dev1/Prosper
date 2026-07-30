from core.dependency_graph import DependencyGraph
import glob

dg = DependencyGraph()
for f in glob.glob('artifacts/prosper-backend/core/*.py'):
    dg.add_file(f, open(f).read())

print(dg.to_dict())