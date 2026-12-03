#include "harness.h"
using namespace risha; using namespace risha::msg;
TEST(dbg) {
  t::Rig r; r.boot(); r.hello();
  fprintf(stderr,"lease %d\n", r.lease(0xC0));
  Posture p; p.pose=1; p.ttl_ms=250; int d; int res=r.cmd(p,&d); fprintf(stderr,"posture res %d det %d\n",res,d);
  for (int i=0;i<200;i++){ if(i%20==0){Renew rn; rn.mask=0xC0; rn.ttl_ms=250; r.post(rn);} r.tick(); if(i%20==0||i>150) fprintf(stderr,"t%d post %d st %d me %d hip %d act %x faults %x\n",i,r.c.posture(),r.c.state(),r.out().motor_enable,r.out().target_cdeg[6],r.c.active_mask(),r.c.faults());}
  for (auto&e: r.events()) fprintf(stderr,"ev %lld reason %lld mask %llx a %lld\n",(long long)e.v[1],(long long)e.v[2],(long long)e.v[3],(long long)e.v[6]);
}
