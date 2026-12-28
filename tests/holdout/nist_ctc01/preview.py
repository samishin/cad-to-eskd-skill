"""Source-specific visualizer: original tessellated PMI in the X/Z plane; run beside authority.stp. Not a general STEP renderer."""
import re,ast
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection
r={int(i):v for i,v in re.findall(r'#(\d+)=(.*?);',open('authority.stp').read(),re.S)}
def coords(n):
    return [(float(x),float(y)) for x,y,z in re.findall(r'\(([-+0-9.Ee]+),([-+0-9.Ee]+),([-+0-9.Ee]+)\)',r[n])]
fig,ax=plt.subplots(figsize=(11,6))
for x,items,col in [(-30,[457,344,458,345],'#1253b1'),(30,[459,346,460,347],'#9c2f22')]:
    for k in items:
        val=r[k]; n=int(re.search(r'#(\d+)',val)[1]); p=coords(n)
        if val.startswith('TESSELLATED_CURVE_SET'):
            lines=ast.literal_eval(val[val.index(',',val.index('#'))+1:-1])
            ax.add_collection(LineCollection([[p[i-1] for i in line] for line in lines],colors=col,linewidths=.6))
        else:
            triangles=ast.literal_eval(val[val.index('),(),(),')+8:-1])
            ax.add_collection(PolyCollection([[p[i-1] for i in t] for t in triangles],facecolors=col,edgecolors='none'))
    ax.add_patch(plt.Circle((x,-25),10,fill=False,color=col,linewidth=1))
ax.autoscale();ax.set_aspect('equal');ax.set_title('Original tessellated PMI in annotation plane (X,Z); circles are nominal geometry witnesses')
fig.savefig('pmi-preview.png',dpi=180)
