"""Red cells that bend because something bends them: a skin that keeps its area, a filling that keeps its volume, a flow that shears them and neighbours that press. No dents painted on.
Position based: every step moves the skin a little, then pulls edges, volume and bending back. 

    python shared/sculpted/cell_press.py 18 shared/sculpted/parts/red_cells.npz        15 seconds; force in shape(): .5 flowing blood, 1 = squeezed through a tight place"""
import numpy as np, time, sys
def disc(n=48,m=18):
    x=np.sin(np.linspace(0,1,m+1)*np.pi/2); z=.5*np.sqrt(np.clip(1-x*x,0,1))*(.207+2.003*x*x-1.123*x**4)
    ring=[(a,b) for a,b in zip(x[1:],z[1:])]+[(a,-b) for a,b in zip(x[1:-1][::-1],z[1:-1][::-1])]
    P=[(0,0,z[0])]; t=np.arange(n)/n*2*np.pi
    for a,b in ring: P+=[(a*np.cos(q),a*np.sin(q),b) for q in t]
    P.append((0,0,-z[0])); q=len(ring); F=[]
    for i in range(n): F.append((0,1+i,1+(i+1)%n)); F.append((len(P)-1,1+(q-1)*n+(i+1)%n,1+(q-1)*n+i))
    for j in range(q-1):
        for i in range(n):
            a,b,c,d=1+j*n+i,1+j*n+(i+1)%n,1+(j+1)*n+(i+1)%n,1+(j+1)*n+i; F+=[(a,d,c),(a,c,b)]
    return np.array(P),np.array(F)
P0,F=disc(); E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); V=len(P0)
from scipy.sparse import coo_matrix, diags
A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(V,V)).tocsr(); D=np.asarray(A.sum(1)).ravel(); Lp=diags(1/D)@A
inc=coo_matrix((np.r_[np.ones(len(E)),-np.ones(len(E))],(np.r_[E[:,0],E[:,1]],np.r_[np.arange(len(E))]*2 if 0 else np.r_[np.arange(len(E)),np.arange(len(E))])),(V,len(E))).tocsr()
vol=lambda P:np.einsum('ij,ij->',P[F[:,0]],np.cross(P[F[:,1]],P[F[:,2]]))/6
L0=np.linalg.norm(P0[E[:,0]]-P0[E[:,1]],axis=1); V0=vol(P0); C0=P0-Lp@P0
def normals(P):
    f=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); N=np.zeros_like(P); [np.add.at(N,F[:,k],f) for k in range(3)]; return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9)
def rot(P):       # the turn that brings the rest shape onto the present one, so that bending is measured without turning
    U,_,Vt=np.linalg.svd(P0.T@(P-P.mean(0))); return U@np.diag([1,1,np.sign(np.linalg.det(U@Vt))])@Vt
def shape(seed,steps=200,force=.5):
    """force 1 = pressed as hard as it goes (some get pointed like mussels), .5 = as in flowing blood."""
    r=np.random.default_rng(seed); P=P0.copy(); q=np.linalg.qr(r.normal(size=(3,3)))[0]; P=P@q
    kind=seed%6                     # what the flow does to it: parachute, slipper, fold, press between two, squeeze, almost free
    axis=r.normal(size=3); axis/=np.linalg.norm(axis); side=np.cross(axis,r.normal(size=3)); side/=np.linalg.norm(side); nb=[]
    nf=[2,2,3,3,4,1][kind]
    for _ in range(nf):             # neighbours: soft balls that come nearer
        d=r.normal(size=3); d/=np.linalg.norm(d); nb.append((d,r.uniform(.7,1.3)))
    n0=P0[0]@q; n0=n0/np.linalg.norm(n0)
    if kind in(2,3): nb[0]=(n0*1.0,r.uniform(.55,.8)); 
    for s in range(steps):
        g=min(1,s/(steps*.6)); x=P-P.mean(0)
        flow=(1-((x@side)**2+(x@np.cross(axis,side))**2)*.8)[:,None]*axis if kind in(0,1) else (x@side)[:,None]*axis
        P=P+flow*.010*g*force*[2.2,1.8,.7,.6,1.0,.8][kind]
        for d,R in nb:
            c=d*(R+1.25-.75*g*(.55+.45*force))+P.mean(0); w=P-c; l=np.linalg.norm(w,axis=1,keepdims=True); P=P+np.where(l<R,(R-l)*w/(l+1e-9),0)*.35*force
        for _ in range(8):
            e=P[E[:,0]]-P[E[:,1]]; l=np.linalg.norm(e,axis=1); k=((l-L0)/(l+1e-9)*.5)[:,None]*e; P=P-(inc@k)/D[:,None]*1.6
            N=normals(P); P=P+N*((V0-vol(P))/11.5)*.6
        Q=rot(P); P=P-.30*((P-Lp@P)-C0@Q)
    return P-P.mean(0)
if __name__=='__main__':
    t=time.time(); K=int(sys.argv[1]); 
    from multiprocessing import Pool
    with Pool(5) as pool: S=pool.map(shape,range(K)); e=np.linalg.norm(S[0][E[:,0]]-S[0][E[:,1]],axis=1)/L0; print(V,'points',round(time.time()-t,1),'s; volume kept',[round(vol(p)/V0,2) for p in S[:6]],'edges',round(e.min(),2),round(e.max(),2)); np.savez_compressed(sys.argv[2],P=np.array(S,'float32'),F=F.astype('int32'),rest=P0.astype('float32'))
