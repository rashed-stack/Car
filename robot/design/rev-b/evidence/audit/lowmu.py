import sys, json
sys.argv=sys.argv[:1]
import exp_glide as E
out={}
cases=[("fwd_stand_0.20_sq",0.20,"stand",0,False),("fwd_tall_0.20_sq",0.20,"tall",0,False),("fwd_stand_0.20_70deg",0.20,"stand",70,False),
       ("depthfault_stand_0.25",0.25,"stand",0,False),("rev_stand_0.05_sq",0.05,"stand",0,True),("rev_stand_0.05_30deg",0.05,"stand",30,True)]
for name,v,pose,ang,rev in cases:
    w=E.cliff_worst(v,pose,ang,rev,mus=(0.3,0.4),masses=("design","cap"))
    out[name]=dict(min_mm=round(w["min_axle_to_edge_mm"],1),all=w["all_margins_mm"],fell=w["any_fell"],worst_mu=w["floor_friction"],worst_mass=w["mass"])
    print(name,out[name],flush=True)
json.dump(out,open(sys.argv[0].replace('.py','')+'_out.json','w'),indent=1)
