
import numpy as np
from typing import Tuple,NamedTuple,Optional


class LinregressResult(NamedTuple):
    slope: float
    intercept: float
    rvalue: float
    pvalue: Optional[float]
    stderr: Optional[float]


def linregress(x,y=None) -> LinregressResult:

    if y is None:
        x = np.asarray(x)
        if x.ndim==2:
            if x.shape[0]==2:
                x,y = x[0],x[1]
            elif x.shape[1]==2:
                x,y = x[:,0],x[:,1]
            else:
                raise ValueError("With only x,expected 2D array with 2 columns or rows")
        else:
            raise ValueError("With only x,expected 2D array")
    
    if np.iscomplexobj(x) or np.iscomplexobj(y):
        raise ValueError("Regression requires real observations")
    x = np.asarray(x,dtype=float).ravel()
    y = np.asarray(y,dtype=float).ravel()
    
    if len(x) != len(y):
        raise ValueError("x and y must have the same length")
    
    n = len(x)
    if n < 2 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Regression requires at least two finite observations")
    if np.all(x == x[0]):
        raise ValueError("Cannot fit constant x")
    if n == 2:
        # No residual degrees of freedom for a line through two points.
        with np.errstate(over="ignore",invalid="ignore",divide="ignore"):
            slope = (y[1]-y[0])/(x[1]-x[0])
            intercept = y[0]-slope*x[0]
        if not np.isfinite([slope,intercept]).all():
            raise ValueError("Non-finite two-point fit")
        return LinregressResult(slope,intercept,np.sign(slope),None,None)
    
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    
    ss_xy = np.sum((x-x_mean)*(y-y_mean))
    ss_xx = np.sum((x-x_mean)**2)
    ss_yy = np.sum((y-y_mean)**2)
    
    if ss_xx==0:
        raise ValueError("Cannot resolve variation in x")
    
    slope = ss_xy/ss_xx
    intercept = y_mean-slope*x_mean
    
    if ss_yy > 0:
        rvalue = ss_xy/np.sqrt(ss_xx*ss_yy)
    else:
        rvalue = 0.0
    
    y_pred = slope*x+intercept
    residuals = y-y_pred
    mse = np.sum(residuals ** 2)/(n-2)
    stderr = np.sqrt(mse/ss_xx)
    if stderr > 0:
        t_stat = slope/stderr
        df = n-2
        pvalue = 2*(1-_t_cdf(abs(t_stat),df))
    else:
        pvalue = 0.0 if slope else 1.0
    if not np.isfinite([slope,intercept,rvalue,pvalue,stderr]).all():
        raise ValueError("Non-finite regression result")
    
    return LinregressResult(slope,intercept,rvalue,pvalue,stderr)


def _t_cdf(t,df):
    if df > 30:
        return _norm_cdf(t)
    else:
        x = df/(df+t*t)
        return 1-0.5*_betainc(df/2,0.5,x)


def _norm_cdf(x):
    return 0.5*(1+np.tanh(np.sqrt(2/np.pi)*(x+0.044715*x ** 3)))


def _betainc(a,b,x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return x ** a*(1-x) ** b


class PCA:
    def __init__(self,n_components=None):
        self.n_components = n_components
        self.components_ = None
        self.explained_variance_ = None
        self.explained_variance_ratio_ = None
        self.mean_ = None
    
    def fit(self,X):
        X = np.asarray(X,dtype=float)
        n_samples,n_features = X.shape
        
        self.mean_ = np.mean(X,axis=0)
        X_centered = X-self.mean_
        
        cov_matrix = np.cov(X_centered,rowvar=False)
        if cov_matrix.ndim==0:
            cov_matrix = np.array([[cov_matrix]])
        
        eigenvalues,eigenvectors = np.linalg.eigh(cov_matrix)
        idx = np.argsort(eigenvalues)[::-1]
        eigenvalues = eigenvalues[idx]
        eigenvectors = eigenvectors[:,idx]
        
        if self.n_components is None:
            n_components = min(n_samples,n_features)
        else:
            n_components = min(self.n_components,n_features)
        
        self.components_ = eigenvectors[:,:n_components].T
        self.explained_variance_ = eigenvalues[:n_components]
        
        total_var = np.sum(eigenvalues)
        if total_var > 0:
            self.explained_variance_ratio_ = eigenvalues[:n_components]/total_var
        else:
            self.explained_variance_ratio_ = np.zeros(n_components)
        
        return self
    
    def transform(self,X):
        X = np.asarray(X,dtype=float)
        X_centered = X-self.mean_
        return np.dot(X_centered,self.components_.T)
    
    def fit_transform(self,X):
        self.fit(X)
        return self.transform(X)


class KDTree:
    
    def __init__(self,data):
        self.data = np.asarray(data,dtype=float)
        self.n = self.data.shape[0]
    
    def query_pairs(self,r,output_type="ndarray"):
        diff = self.data[:,np.newaxis,:]-self.data[np.newaxis,:,:]
        distances = np.sqrt(np.sum(diff ** 2,axis=2))
        i_indices,j_indices = np.where(distances <= r)
        mask = i_indices < j_indices
        pairs = np.column_stack([i_indices[mask],j_indices[mask]])
        return pairs


def adjust_text(texts, x=None, y=None, ax=None, avoid_self=False, **kwargs):
    """Compatibility entry point for callers of the former plotting helper."""
    if __package__:
        from .plot_labels import adjust_text as place
    else:
        from plot_labels import adjust_text as place
    return place(texts, x=x, y=y, ax=ax, avoid_self=avoid_self, **kwargs)
