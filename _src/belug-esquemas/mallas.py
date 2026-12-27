"""Saca las mallas del STEP: python3 mallas.py <pieza.stp> <salida.pkl>. Lista de [ruta, color, V, F, N, sólido] en mm, con las normales de la superficie CAD. Necesita cadquery-ocp.
Teselado angular de 0,2 rad en motores, soportes, tacos y pasadores, para que se vean redondos."""
import re
import sys,time,pickle,numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType, XCAFDoc_ShapeTool
from OCP.TDF import TDF_Label
import OCP.OCP as _O
TDF_LabelSequence=_O.collections.Sequence_TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.StdPrs import StdPrs_ToolTriangulatedShape
from OCP.TopLoc import TopLoc_Location
from OCP.Quantity import Quantity_Color
t=time.time()
doc=TDocStd_Document(TCollection_ExtendedString('d')); r=STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
print(r.ReadFile(sys.argv[1])); r.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def name(l):
    n=TDataStd_Name(); return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),n) else '?'
out=[]
FINO=re.compile('PIN|motor_F2004|Soporte_motor|Placa_asiento|Taco')
GRUESO=re.compile('GC2011|conector_br|conector_ba|bastidor|7046|1207')     # piezas pequeñas de dentro
def color(f):
    c=Quantity_Color()
    for ty in (XCAFDoc_ColorType.XCAFDoc_ColorSurf,XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if ct.GetColor_s(f,ty,c) if isinstance(f,TDF_Label) else ct.GetColor(f,ty,c): return (round(c.Red(),2),round(c.Green(),2),round(c.Blue(),2))
def mesh(s,nm,ref):
    """Devuelve {(sólido, color): (V, F, N)}: los colores por cara y los sólidos de una pieza múltiple salen separados."""
    base=color(ref); BRepTools.Clean_s(s); BRepMesh_IncrementalMesh(s,*((.03,False,.2,True) if FINO.search(nm) else (.06,False,.4,True) if GRUESO.search(nm) else (.08,False,.25,True))); G={}
    so=[]; e=TopExp_Explorer(s,TopAbs_SOLID)
    while e.More(): so.append(e.Current()); e.Next()
    for k,sol in enumerate(so or [s]):
        cs=color(sol.Located(TopLoc_Location())) or color(sol) or base; e=TopExp_Explorer(sol,TopAbs_FACE)
        while e.More():
            f=TopoDS.Face(e.Current()); L=TopLoc_Location(); T=BRep_Tool.Triangulation_s(f,L)
            if T:
                V,F,N=G.setdefault((k,color(f.Located(TopLoc_Location())) or color(f) or cs),([],[],[])); n=len(V)
                tr=L.Transformation(); StdPrs_ToolTriangulatedShape.ComputeNormals_s(f,T); inv=f.Orientation()==TopAbs_REVERSED
                for i in range(1,T.NbNodes()+1):
                    p=T.Node(i).Transformed(tr); V.append((p.X(),p.Y(),p.Z())); d=T.Normal(i).Transformed(tr); N.append((-d.X(),-d.Y(),-d.Z()) if inv else (d.X(),d.Y(),d.Z()))
                for i in range(1,T.NbTriangles()+1):
                    a,b,c=T.Triangle(i).Get()
                    if inv: b,c=c,b
                    F.append((n+a-1,n+b-1,n+c-1))
            e.Next()
    return {k:tuple(map(np.array,v)) for k,v in G.items() if v[1]}
def walk(l,loc,path,d):
    ref=TDF_Label(); 
    if st.IsReference_s(l): st.GetReferredShape_s(l,ref); loc=loc.Multiplied(st.GetLocation_s(l)); nm=name(l)+'|'+name(ref)
    else: ref=l; nm=name(l)
    if st.IsAssembly_s(ref):
        q=TDF_LabelSequence(); st.GetComponents_s(ref,q)
        for i in range(1,q.Length()+1): walk(q.Value(i),loc,path+'/'+nm,d+1)
    else:
        s=st.GetShape_s(ref).Located(loc)
        for (k,col),(V,F,N) in mesh(s,nm,ref).items(): out.append((path+'/'+nm,col,V,F,N,k)); print(nm,k,col,len(F),V.min(0).round(1),V.max(0).round(1))
q=TDF_LabelSequence(); st.GetFreeShapes(q)
for i in range(1,q.Length()+1): walk(q.Value(i),TopLoc_Location(),'',0)
pickle.dump(out,open(sys.argv[2],'wb')); print(len(out),sum(len(o[3]) for o in out),time.time()-t)
