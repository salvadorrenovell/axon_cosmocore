"""CLI for the maintained AXON pipeline."""
import os
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import json,argparse,sys
from pathlib import Path


def main():
    if any(v=="--science" or v.startswith("--science=") for v in sys.argv[1:]):
        parser=argparse.ArgumentParser(allow_abbrev=False)
        parser.add_argument("--science",required=True,type=Path)
        parser.add_argument("--out",required=True,type=Path)
        args=parser.parse_args()
        from axon.pipeline.science import run
        return run(args.science,args.out)
    p=argparse.ArgumentParser(description='AXON 2.7 · cálculo local y control Planck')
    p.epilog='Regresion integrada: --science CONFIG.json --out DIRECTORIO_NUEVO'
    p.add_argument('--precision',choices=['lite','full'],default='lite')
    p.add_argument('--model',choices=['LCDM','wCDM','oLCDM','CPL'],default='LCDM')
    p.add_argument('--planck-backend',choices=['clik','clipy'],default='clik')
    p.add_argument('--clik-file',action='append')
    p.add_argument('--joint',type=Path,help='Diseño JSON de inferencia conjunta experimental')
    p.add_argument('--checks',type=Path,help='Controles de clik por archivo')
    p.add_argument('--point',type=Path,help='JSON con params y nuisance')
    p.add_argument('--plan',type=Path,help='Plan JSON exportado por Experimentos')
    p.add_argument('--study',type=Path,help='Carpeta de lote terminado')
    p.add_argument('--references',type=Path)
    p.add_argument('--resume',type=Path,help='Lite: checkpoint.npz. Full: chain.h5 junto a --joint y --checks')
    p.add_argument('--out',type=Path,default=Path.home()/'AXON'/'runs')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--mpi',action='store_true',help='MPI experimental, un coordinador y N-1 procesos')
    group.add_argument('--workers',type=int,help='Procesos locales de Precision')
    p.add_argument('--stop-file',type=Path,help='Pausa al finalizar un bloque si existe el archivo')
    a=p.parse_args()
    if not a.mpi and any(int(os.getenv(k,'1'))>1 for k in
            ('OMPI_COMM_WORLD_SIZE','PMI_SIZE','MV2_COMM_WORLD_SIZE','PMIX_UNIV_SIZE','SLURM_STEP_NUM_TASKS')):
        p.error('Varios procesos requieren --mpi')
    if a.workers is not None and a.workers<1:
        p.error('Se requiere al menos un proceso')
    if (a.mpi or a.workers or a.stop_file) and not (a.precision=='full' and a.joint and a.checks):
        p.error('Se requiere --precision full --joint y --checks')
    if a.planck_backend!='clik' and a.precision!='full':
        p.error('clipy requiere --precision full')
    if a.precision=='full':
        if a.plan or a.study or a.references or (a.resume and not a.joint) or (a.point and a.joint):
            p.error('No se pueden mezclar acciones Lite y Precision')
        if a.joint and not a.checks:
            p.error('La inferencia conjunta requiere --checks')
        if a.joint:
            from axon.pipeline.parallel import launch
            launch(a)
            return
        from axon.pipeline.precision import load_clik,point,specification
        likelihoods=load_clik(a.clik_file,a.planck_backend)
        checks=None
        if a.checks:
            from axon.pipeline.joint import checked
            checks=checked(a.clik_file,likelihoods,json.loads(a.checks.read_text('utf8')),a.checks.parent)
        if a.point:
            data=json.loads(a.point.read_text('utf8'))
            result=point(likelihoods,a.model,data['params'],data['nuisance'])
        else:
            result=dict(scope='metadata only',specifications=[specification(v) for v in likelihoods])
        result['backend']=a.planck_backend
        result['checks']=checks
        result['files']=a.clik_file
        print(json.dumps(result,indent=2,allow_nan=False))
        return
    if a.joint or a.checks or a.point or a.clik_file or sum(bool(v) for v in (a.plan,a.study,a.resume))!=1 or (a.references and not a.study):
        p.error('Lite requiere una única acción entre --plan, --study y --resume. No admite clik.')
    if a.study:
        from axon.pipeline.study import study
        print(study(a.study,json.loads(a.references.read_text('utf8')) if a.references else None))
    elif a.resume:
        from axon.pipeline.campaign import Campaign
        from axon.config import AxonConfig
        runner=Campaign(AxonConfig(output_dir=str(a.out)),resume=a.resume)
        result=runner.run()
        print(runner.path,result['state'])
        if result['state']!='criteria_met':
            raise SystemExit(3)
    else:
        from axon.pipeline.batch import Batch,load_plan
        b=Batch(load_plan(a.plan,a.out),a.out)
        b.run(lambda i,state,p,m:print(i+1,state,m,flush=True) if state!='running' else None)
        print(b.path)
        if any(r['state']!='complete' for r in b.rows):
            raise SystemExit(1)


if __name__=='__main__':
    try:
        main()
    except InterruptedError as e:
        print('Pausa confirmada',str(e),file=sys.stderr)
        raise SystemExit(75) from e
    except Exception as e:
        print('AXON · '+str(e),file=sys.stderr)
        raise SystemExit(2) from e
