"""Seed successful and failed import histories on the disposable loopback app."""
import httpx

with httpx.Client(base_url='http://127.0.0.1:8018',timeout=20) as c:
    c.post('/api/auth/login',json={'username':'admin','password':'TestOnly!234'}).raise_for_status()
    source='First Name,Last Name,Email,Phone,City,Total Experience,Status\nPriya,Example,priya@example.test,0000000000,Pune,4,Active\nIsha,Example,isha@example.test,0000000003,Pune,2,Active\n'
    result=c.post('/api/import/candidates',files={'file':('candidate-corrected.csv',source.encode(),'text/csv')})
    result.raise_for_status()
    print(result.json())
