import sys, json
sys.argv=sys.argv[:1]
import exp_glide as E
out={}
for mu in (0.3,0.4,0.5):
    for pose in ("sit","stand","tall"):
        for d in ("side","front","rear"):
            try:
                r=E.tilt_run(pose,d,"centre",mu=mu)
            except Exception as e:
                print(mu,pose,d,'ERR',e); continue
            out["%s_%s_%.1f"%(pose,d,mu)]=dict(lift=r["lift_off_deg"],yaw=r["yaw_slip_deg"],mode=r["failure_mode"])
            print(mu,pose,d,out["%s_%s_%.1f"%(pose,d,mu)],flush=True)
json.dump(out,open(sys.argv[0].replace('.py','_out.json'),'w'),indent=1)
