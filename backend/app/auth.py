"""Explicit local identities or verified asymmetric Supabase JWT; no body identity."""
from dataclasses import dataclass, field
import ipaddress
import json
import os
from pathlib import Path
import time
from urllib.parse import urlparse
from uuid import UUID
import jwt

DEFAULT_SCOPES = {'PM': {'notion'}, 'DEV': {'github','supabase'}, 'ADMIN': {'github','supabase','notion'}}

@dataclass(frozen=True)
class Identity:
    id: str
    role: str | None

@dataclass
class Settings:
    auth_mode: str = 'supabase'
    database: str = field(default='',repr=False)
    local_secret: str = field(default='',repr=False)
    issuer: str = ''
    audience: str = 'authenticated'
    jwks_url: str = ''
    lease_seconds: int = 60
    scopes: dict = field(default_factory=lambda: {k:set(v) for k,v in DEFAULT_SCOPES.items()})

    @classmethod
    def from_env(cls):
        secret_file=os.environ.get('OPTIMESH_LOCAL_SECRET_FILE')
        scopes=json.loads(os.environ.get('OPTIMESH_ROLE_SCOPES',json.dumps({k:sorted(v) for k,v in DEFAULT_SCOPES.items()})))
        return cls(auth_mode=os.environ.get('OPTIMESH_AUTH_MODE','supabase'),
                   database=os.environ.get('OPTIMESH_DATABASE_URL',''),
                   local_secret=Path(secret_file).read_text().strip() if secret_file else '',
                   issuer=os.environ.get('OPTIMESH_JWT_ISSUER',''),
                   audience=os.environ.get('OPTIMESH_JWT_AUDIENCE','authenticated'),
                   jwks_url=os.environ.get('OPTIMESH_JWKS_URL',''),
                   scopes={k:set(v) for k,v in scopes.items()})

    def validate(self):
        if not self.database or self.lease_seconds < 1:
            raise ValueError('database and positive lease required')
        if set(self.scopes) != {'PM','DEV','ADMIN'} or any(not set(v) <= {'github','supabase','notion'} for v in self.scopes.values()):
            raise ValueError('invalid server scope policy')
        if self.auth_mode=='local':
            if len(self.local_secret)<32 or '://' in self.database:
                raise ValueError('local mode requires local SQLite and a private random secret of >=32 characters')
        elif self.auth_mode=='supabase':
            if not self.database.startswith(('postgresql://','postgres://')):
                raise ValueError('production requires PostgreSQL DSN')
            issuer=urlparse(self.issuer); jwks=urlparse(self.jwks_url)
            if issuer.scheme!='https' or jwks.scheme!='https' or issuer.netloc!=jwks.netloc or not self.audience:
                raise ValueError('HTTPS issuer and same-origin configured JWKS are required')
        else:
            raise ValueError('explicit local or supabase auth mode required')

class Verifier:
    def __init__(self, settings):
        settings.validate(); self.settings=settings
        self.jwks=jwt.PyJWKClient(settings.jwks_url,timeout=5) if settings.auth_mode=='supabase' else None

    def verify(self, token, peer):
        s=self.settings
        if s.auth_mode=='local':
            try: loopback=ipaddress.ip_address(peer).is_loopback
            except ValueError: loopback=False
            if not loopback:
                raise PermissionError('local auth requires loopback peer')
            key=s.local_secret; algorithms=['HS256']; issuer='optimesh-local'; audience='optimesh-local'
        else:
            header=jwt.get_unverified_header(token)
            if header.get('alg') not in ('RS256','ES256'):
                raise jwt.InvalidAlgorithmError('asymmetric JWT required')
            key=self.jwks.get_signing_key_from_jwt(token).key
            algorithms=['RS256','ES256']; issuer=s.issuer; audience=s.audience
        claims=jwt.decode(token,key,algorithms=algorithms,issuer=issuer,audience=audience,
            options={'require':['exp','iat','iss','aud','sub']})
        uid=str(UUID(claims['sub']))
        # app_metadata is server-managed in Supabase, unlike user_metadata.
        metadata=claims.get('app_metadata')
        role=metadata.get('optimesh_role') if isinstance(metadata,dict) else None
        if type(role) is not str or role not in ('PM','DEV','ADMIN'): role=None
        return Identity(uid,role)

def issue_local_token(settings, user, role, expires_in=3600, issuer='optimesh-local', audience='optimesh-local'):
    if settings.auth_mode!='local': raise ValueError('local tokens disabled')
    now=int(time.time())
    return jwt.encode({'sub':str(UUID(user)), 'iss':issuer,'aud':audience,'iat':now,'nbf':now,
        'exp':now+expires_in,'app_metadata':{'optimesh_role':role}},settings.local_secret,algorithm='HS256')
