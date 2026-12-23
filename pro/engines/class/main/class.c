/** @file class.c
 * Julien Lesgourgues, 17.04.2011
 */

#include "class.h"

int main(int argc, char **argv) {

  struct precision pr;        /* for precision parameters */
  struct background ba;       /* for cosmological background */
  struct thermodynamics th;           /* for thermodynamics */
  struct perturbations pt;         /* for source functions */
  struct primordial pm;       /* for primordial spectra */
  struct fourier fo;        /* for non-linear spectra */
  struct transfer tr;        /* for transfer functions */
  struct harmonic hr;          /* for output spectra */
  struct lensing le;          /* for lensed spectra */
  struct distortions sd;      /* for spectral distortions */
  struct output op;           /* for output files */
  ErrorMsg errmsg;            /* for error messages */

  if (input_init(argc, argv,&pr,&ba,&th,&pt,&tr,&pm,&hr,&fo,&le,&sd,&op,errmsg) == _FAILURE_) {
    printf("\n\nError running input_init \n=>%s\n",errmsg);
    return _FAILURE_;
  }

  if (background_init(&pr,&ba) == _FAILURE_) {
    printf("\n\nError running background_init \n=>%s\n",ba.error_message);
    return _FAILURE_;
  }

  if (thermodynamics_init(&pr,&ba,&th) == _FAILURE_) {
    printf("\n\nError in thermodynamics_init \n=>%s\n",th.error_message);
    return _FAILURE_;
  }


  /* AXON single-evaluation protocol. Each subprocess handles one cosmology. */
  int grow, count, last=0;
  if (scanf("%d %d",&grow,&count)!=2 || count<1) return 2;
  double s8=0,fs=0;
  if (grow) {
    if (perturbations_init(&pr,&ba,&th,&pt)) {puts(pt.error_message);return 3;}
    if (primordial_init(&pr,&pt,&pm)) {puts(pm.error_message);return 4;}
    if (fourier_init(&pr,&ba,&th,&pt,&pm,&fo)) {puts(fo.error_message);return 5;}
    double vals[3],zs[3]={0.,.066,.068};
    for(int i=0;i<3;i++){
      if (fourier_sigmas_at_z(&pr,&ba,&fo,8./ba.h,zs[i],fo.index_pk_m,out_sigma,&vals[i])) {
        puts(fo.error_message);return 6;
      }
    }
    s8=vals[0];fs=-1.067*(vals[2]-vals[1])/.002;
  }
  printf("AXON_RESULT %.16g %.16g %.16g %.16g %.16g %.16g %.16g\n",th.rs_d,th.z_d,th.z_star,th.rs_star,th.ra_star,s8,fs);
  double *v=malloc(ba.bg_size*sizeof(double));
  if(!v)return 7;
  for(int i=0;i<count;i++){
    double z;
    if(scanf("%lf",&z)!=1)return 8;
    if(background_at_z(&ba,z,long_info,inter_normal,&last,v)){puts(ba.error_message);return 9;}
    printf("%.16g %.16g\n",v[ba.index_bg_H]*299792.458,v[ba.index_bg_ang_distance]);
  }
  free(v);
  return 0;
}
