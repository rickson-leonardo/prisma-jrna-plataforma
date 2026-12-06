# Confere as 4 importacoes de 2026 (NF-e, DI, AFRMM, DARE) a partir dos PDFs. So leitura; requer pdftotext.
# Uso: PYTHONIOENCODING=utf-8 python docs/revisao_d3_sql/conferir_importacoes.py "<raiz>/D4/Goiania_PDFs_individuais"
import subprocess, re, glob, sys, os
from decimal import Decimal as D, ROUND_HALF_UP as R
q=lambda x: x.quantize(D('0.01'), R)
BASE=sys.argv[1]
def txt(p): return subprocess.run(['pdftotext','-q','-layout',p,'-'],capture_output=True).stdout.decode('utf-8','replace')
def num(s): return D(s.replace('.','').replace(',','.'))
N=r'(\d{1,3}(?:\.\d{3})*,\d{2})'
ok=lambda c: 'OK ' if c else 'XX '
for m in ('2026-02','2026-04','2026-06','2026-08'):
    d=os.path.join(BASE,m,'Movimentacao')
    f=lambda pat: glob.glob(os.path.join(d,pat))[0]
    nfe,di,dare,afr,dicomp,darecomp=txt(f('*NFe-entrada*')),txt(f('*Extrato-DI*')),txt(f('*DARE-GO-ICMS*')),txt(f('*Guia-AFRMM*')),txt(f('*DI*_02_Comprovante*')),txt(f('*DARE*ICMS*') .replace('_01_Guia-DARE-GO-ICMS-importacao','_02_Comprovante-pagto-tributo'))
    print(f'================ {m}  DI', re.search(r'(\d{2}/\d{7}-\d)',di).group(1))
    # itens NF-e
    itens=re.findall(r'^\s*(\S+)\s+(.+?)\s+(40\d\d\.\d\d\.\d\d)\s+(\d+)\s+'+N+r'\s+'+N+r'\s+'+N+r'\s+'+N+r'\s+'+N,nfe,re.M)
    tot=[D(0)]*5; errs=[]
    for cod,desc,ncm,qtd,*v in itens:
        va,ii,ipi,pis,cof=map(num,v)
        aii,aipi=(D('0.144'),D('0.15')) if ncm.startswith('4011') else (D('0.16'),D('0.0975'))
        exp=[q(va*aii),q((va+ii)*aipi),q(va*D('0.02')),q(va*D('0.095'))]
        diff=[a-b for a,b in zip([ii,ipi,pis,cof],exp)]
        if any(diff): errs.append(f'{cod}: dif II/IPI/PIS/COF = {diff}')
        tot=[a+b for a,b in zip(tot,[va,ii,ipi,pis,cof])]
    print(f'  itens NF-e: {len(itens)}; soma VA/II/IPI/PIS/COF = {tot}')
    for e in errs: print('   item ', e)
    nt=re.search(r'TOTAIS\s+'+r'\s+'.join([N]*5),nfe); ntot=list(map(num,nt.groups()))
    print('  ',ok(ntot==tot),'totais da NF-e = soma dos itens', ntot)
    # DI
    dt=re.search(r'TOTAIS\s+'+r'\s+'.join([N]*5),di); dtot=list(map(num,dt.groups()))
    print('  ',ok(dtot==ntot),'totais DI = totais NF-e', dtot)
    adds=re.findall(r'^\s*00\d\s+NCM\s+(\S+).*?'+r'\s+'.join([N]*5),di,re.M)
    for a in adds:
        va,ii,ipi,pis,cof=map(num,a[1:]); aii,aipi=(D('0.144'),D('0.15')) if a[0].startswith('4011') else (D('0.16'),D('0.0975'))
        exp=[q(va*aii),q((va+ii)*aipi),q(va*D('0.02')),q(va*D('0.095'))]
        print('  ',ok([ii,ipi,pis,cof]==exp),f'adição NCM {a[0]} recalculada', '' if [ii,ipi,pis,cof]==exp else f'esperado {exp} lido {[ii,ipi,pis,cof]}')
    fob=re.search(r'USD\s+([\d,]+\.\d\d)\s+R\$',di); taxa=re.search(r'USD\s*.\s*(\d\.\d{4})',di); fs=re.search(r'USD\s+([\d,]+\.\d\d)\s*$',di,re.M)
    sisc=num(re.findall(N,di.split('TOTAL DEBITADO')[1])[0]); totdeb=num(re.findall(N,di.split('TOTAL DEBITADO')[1])[1])
    print('  ',ok(sum(dtot[1:])+sisc==totdeb),f'débito DI = II+IPI+PIS+COF+Siscomex ({sisc}) = {totdeb}')
    print('  ',ok(num(re.search(N,dicomp).group(1))==totdeb),'comprovante de débito da DI confere')
    # AFRMM
    fr=re.search(r'R\$\s*'+N+r'\s*\(USD\s*([\d,]+\.\d\d)\s*.\s*(\d\.\d{4})',afr); afrmm=num(re.findall(r'R\$\s*'+N,afr)[1])
    print('  ',ok(q(num(fr.group(1))*D('0.25'))==afrmm),f'AFRMM 25% s/ frete {fr.group(1)} = {afrmm}')
    # DARE
    comp=list(map(num,re.findall(N,dare.split('Componente')[1])))
    va,ii,ipi,iof,sisc2,afr2,sub,base=comp[:8]
    aliq=num(re.search(r'\(1\s*.\s*'+N+r'%',dare).group(1))/100; icms=comp[9] if comp[8]==aliq*100 else comp[8]
    print('   alíquota ICMS na DARE:', aliq*100, '%')
    print('  ',ok([va,ii,ipi]==dtot[:3] and sisc2==sisc and afr2==afrmm),f'DARE usa VA/II/IPI da DI, Siscomex {sisc2}, AFRMM {afr2}; IOF {iof}')
    print('  ',ok(q(sub/(1-aliq))==base and q(base*aliq)==icms),f'DARE por dentro: subtotal {sub} → base {base} → ICMS {icms}')
    nb=num(re.search(r'BASE ICMS-IMPORTA..O\s*\n.*?R\$\s*'+N,nfe,re.S).group(1)); ntail=list(map(num,re.findall(r'R\$\s*'+N,nfe.split('TOTAIS DA NOTA')[1])))
    print('  ',ok(nb==base and ntail[1]==icms),f'NF-e base {nb} / ICMS {ntail[1]} = DARE')
    print('  ',ok(sum(ntot)+icms+iof+sisc+afrmm==ntail[-1]),f'total NF-e {ntail[-1]}')
    pago=num(re.search(N,darecomp).group(1)); print('  ',ok(pago==icms),f'comprovante DARE pago {pago}')
    bc=q((sub+dtot[3]+dtot[4])/D('0.81')); ic=q(bc*D('0.19'))
    b2=q(sub/D('0.81')); i2=q(b2*D('0.19'))
    print(f'   >> só alíquota 19% (sem PIS/Cofins): base {b2} ICMS {i2} dif {i2-icms}')
    print(f'   >> CORRETO com PIS/Cofins: base {bc}  ICMS {ic}  diferença a recolher {ic-icms}')
