from .base import LikelihoodBase
from axon.data.observations import Block, load


class PantheonLikelihood(LikelihoodBase):
    name = "snia"

    def __init__(self):
        self.block = None

    def set_data(self, data, covariance=None):
        self.block = Block(self.name,data,covariance)

    def load_data(self,path=None):
        self.block = load(self.name,path)

    def loglike(self,provider,theta=None):
        if self.block is None:
            raise ValueError("No data")
        return self.block.loglike(provider,theta)
