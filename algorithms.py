def sort_records(rows, key, algorithm, descending=True):
    a=list(rows); comparisons=0
    def before(x,y):
        nonlocal comparisons
        comparisons+=1
        return x[key]>y[key] if descending else x[key]<y[key]
    def merge(a):
        if len(a)<2:return a
        m=len(a)//2; l=merge(a[:m]); r=merge(a[m:]); out=[]; i=j=0
        while i<len(l) and j<len(r):
            if before(r[j],l[i]):out.append(r[j]);j+=1
            else:out.append(l[i]);i+=1
        return out+l[i:]+r[j:]
    def quick(a):
        if len(a)<2:return a
        p=a[len(a)//2]; l=[]; e=[]; r=[]
        for x in a:
            if before(x,p):l.append(x)
            elif before(p,x):r.append(x)
            else:e.append(x)
        return quick(l)+e+quick(r)
    if algorithm=='Merge':a=merge(a)
    elif algorithm=='Quick':a=quick(a)
    elif algorithm=='Bubble':
        for i in range(len(a)-1):
            changed=False
            for j in range(len(a)-1-i):
                if before(a[j+1],a[j]):a[j],a[j+1]=a[j+1],a[j];changed=True
            if not changed:break
    elif algorithm=='Selection':
        for i in range(len(a)):
            k=i
            for j in range(i+1,len(a)):
                if before(a[j],a[k]):k=j
            a[i],a[k]=a[k],a[i]
    elif algorithm=='Insertion':
        for i in range(1,len(a)):
            x=a[i];j=i-1
            while j>=0 and before(x,a[j]):a[j+1]=a[j];j-=1
            a[j+1]=x
    elif algorithm=='Heap':
        def sift(n,i):
            while True:
                k=i
                for j in (2*i+1,2*i+2):
                    if j<n and before(a[k],a[j]):k=j
                if k==i:return
                a[i],a[k]=a[k],a[i];i=k
        for i in range(len(a)//2-1,-1,-1):sift(len(a),i)
        for i in range(len(a)-1,0,-1):a[0],a[i]=a[i],a[0];sift(i,0)
    return a,comparisons
