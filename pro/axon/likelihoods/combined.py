from .snia import PantheonLikelihood
from .bao import BAOLikelihood

LIKELIHOOD_REGISTRY = {"snia":PantheonLikelihood,"bao":BAOLikelihood,"bao_desi":BAOLikelihood}


class CombinedLikelihood:
    def __init__(self,likelihoods,model=None,data_dir=None):
        if data_dir is not None:
            raise ValueError("Provide configured likelihood instances for custom data")
        self._likelihoods=[]
        for item in (likelihoods.values() if isinstance(likelihoods,dict) else likelihoods):
            if isinstance(item,str):
                item=LIKELIHOOD_REGISTRY[item]()
                item.load_data()
            self._likelihoods.append(item)
        if not self._likelihoods or len(set(self.dataset_names))!=len(self._likelihoods):
            raise ValueError("Empty or duplicate likelihood")
        self.model=model

    def loglike(self,provider,theta=None):
        return sum(x.loglike(provider,theta) for x in self._likelihoods)

    def compute_loglike(self,params):
        if self.model is None:
            raise ValueError("Supply a BoltzmannCode model")
        self.model.set_params(params,background=True)
        return self.loglike(self.model,params)

    @property
    def dataset_names(self):
        return [x.name for x in self._likelihoods]
