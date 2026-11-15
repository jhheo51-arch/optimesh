import secrets
import time
from types import SimpleNamespace
from uuid import uuid4
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from app.auth import Settings, Verifier, Identity

@pytest.fixture
def auth():
    private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    settings=Settings(database='postgresql://configured-later/db',issuer='https://example.invalid/auth/v1',jwks_url='https://example.invalid/auth/v1/.well-known/jwks.json')
    verifier=Verifier(settings)
    # Only key retrieval is substituted; real asymmetric JWT cryptography is used.
    class Keys:
        def get_signing_key_from_jwt(self,token): return SimpleNamespace(key=private.public_key())
    verifier.jwks=Keys()
    now=int(time.time())
    claims={'sub':str(uuid4()),'iss':settings.issuer,'aud':settings.audience,'iat':now,'nbf':now,'exp':now+300,'app_metadata':{'optimesh_role':'DEV'}}
    return private,verifier,claims

def test_verified_server_role(auth):
    key,verifier,claims=auth
    assert verifier.verify(jwt.encode(claims,key,algorithm='RS256'),'203.0.113.1')==Identity(claims['sub'],'DEV')

@pytest.mark.parametrize('change',['signature','expiry','issuer','audience','future','missing_exp','subject','hs_confusion','user_metadata'])
def test_asymmetric_fail_closed(auth,change):
    key,verifier,claims=auth
    if change=='expiry': claims['exp']=int(time.time())-1
    if change=='issuer': claims['iss']='https://evil.invalid'
    if change=='audience': claims['aud']='evil'
    if change=='future': claims['nbf']=int(time.time())+500
    if change=='missing_exp': del claims['exp']
    if change=='subject': claims['sub']='not-a-uuid'
    if change=='signature': key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    if change=='user_metadata':
        claims.pop('app_metadata');claims['user_metadata']={'optimesh_role':'ADMIN'}
        assert verifier.verify(jwt.encode(claims,key,algorithm='RS256'),'203.0.113.1').role is None
        return
    token=jwt.encode(claims,key,algorithm='RS256') if change!='hs_confusion' else jwt.encode(claims,secrets.token_urlsafe(48),algorithm='HS256')
    with pytest.raises((jwt.PyJWTError,ValueError)):
        verifier.verify(token,'203.0.113.1')

def test_supabase_nbf_optional_but_validated_when_present(auth):
    key,verifier,claims=auth
    del claims['nbf']
    assert verifier.verify(jwt.encode(claims,key,algorithm='RS256'),'203.0.113.1').role=='DEV'
