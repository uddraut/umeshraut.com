"""Isolated tests: temporary SQLite, mock broker, no real orders or credentials."""
import copy
import os
import tempfile
import unittest
from unittest.mock import patch

TEMP = tempfile.TemporaryDirectory(prefix="umex-test-")
os.environ["UMEX_STATE_DIR"] = TEMP.name
os.environ["UMEX_DATABASE_URL"] = f"sqlite:///{TEMP.name}/test.db"

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select, inspect
from backend.app.config import ROOT
from backend.app.database import Base, BrokerAccount, SessionLocal, engine
from backend.app.main import app
from backend.app.market_data import content_hash, parse_csv, sample_bars, validate_bars
from backend.app.research import run_study
from backend.app.schemas import StrategyConfig
from backend.app.security import decrypt, limiter
from backend.app.strategy_engine import REGISTRY, ema, rsi
from backend.app.broker import TokenException

HEADERS = {"X-UMEX-Request": "1", "Origin": "http://localhost:8000"}
PASSWORD = "Test-only-password-42!"


class API(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        command.upgrade(Config(str(ROOT / "backend/alembic.ini")), "head")

    def setUp(self):
        with engine.begin() as connection:
            for table in reversed(Base.metadata.sorted_tables):
                connection.execute(table.delete())
        limiter.events.clear()
        self.owner = TestClient(app, headers=HEADERS)
        self.addCleanup(self.owner.close)
        result = self.owner.post('/api/v1/auth/setup', json={"name":"Test Owner","email":"owner@example.test","password":PASSWORD})
        self.assertEqual(result.status_code, 200, result.text)
        self.owner_id = result.json()['id']

    def invite(self, role='research'):
        response = self.owner.post('/api/v1/admin/invitations', json={"name":"Second User","email":f"{role}@example.test","role":role})
        self.assertEqual(response.status_code, 200)
        token = response.json()['invite_url'].split('invite=')[1]
        client = TestClient(app, headers=HEADERS)
        self.addCleanup(client.close)
        response = client.post('/api/v1/auth/accept-invitation', json={"token":token,"password":PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)
        return client, response.json()['id'], token

    def sample(self):
        response = self.owner.post('/api/v1/datasets/sample')
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['id']

    def test_migration_and_health(self):
        self.assertIn('strategy_versions', inspect(engine).get_table_names())
        self.assertEqual(self.owner.get('/api/v1/health').json()['live_trading'], False)
        command.upgrade(Config(str(ROOT / 'backend/alembic.ini')), 'head')
        self.assertEqual(self.owner.get('/api/v1/auth/me').status_code, 200)

    def test_bootstrap_is_one_time_and_csrf_enforced(self):
        body={"name":"Intruder","email":"intruder@example.test","password":PASSWORD}
        self.assertEqual(self.owner.post('/api/v1/auth/setup',json=body).status_code,409)
        self.assertEqual(TestClient(app).post('/api/v1/auth/login',json=body).status_code,403)
        self.assertEqual(self.owner.post('/api/v1/datasets/sample',headers={'Origin':'https://evil.example'}).status_code,403)

    def test_sessions_login_logout(self):
        token=self.owner.cookies.get('umex_session')
        response=self.owner.post('/api/v1/auth/logout')
        self.assertEqual(response.status_code,200)
        self.owner.cookies.set('umex_session',token)
        self.assertEqual(self.owner.get('/api/v1/auth/me').status_code,401)
        response=self.owner.post('/api/v1/auth/login',json={'email':'owner@example.test','password':PASSWORD})
        self.assertEqual(response.status_code,200)
        self.assertIn('HttpOnly',response.headers['set-cookie'])
        self.assertIn('SameSite=lax',response.headers['set-cookie'])

    def test_tenant_isolation_dataset_run_strategy_export(self):
        dataset=self.sample()
        cfg=StrategyConfig().model_dump()
        strategy=self.owner.post('/api/v1/strategies',json={'name':'Private strategy','config':cfg}).json()['id']
        run=self.owner.post('/api/v1/research/runs',json={'dataset_id':dataset,'config':cfg,'strategy_version_id':strategy}).json()['id']
        other,_,_=self.invite()
        for path in [f'/datasets/{dataset}',f'/research/runs/{run}',f'/research/runs/{run}/export']:
            self.assertEqual(other.get('/api/v1'+path).status_code,404)
        self.assertEqual(other.get('/api/v1/datasets').json(),[])
        self.assertEqual(other.get('/api/v1/strategies').json(),[])
        self.assertEqual(other.get('/api/v1/research/runs').json(),[])
        self.assertEqual(other.get('/api/v1/admin/users').status_code,403)
        self.assertEqual(other.post('/api/v1/research/runs',json={'dataset_id':dataset,'config':cfg}).status_code,404)
        self.assertEqual(other.post('/api/v1/strategies',json={'name':'Stolen','config':cfg,'parent_id':strategy}).status_code,404)
        self.assertEqual(other.get('/api/v1/brokers/kite').json()['configured'],False)

    def test_invitation_single_use_and_suspension(self):
        other,user_id,token=self.invite()
        self.assertEqual(other.post('/api/v1/auth/accept-invitation',json={'token':token,'password':PASSWORD}).status_code,400)
        self.assertEqual(self.owner.post(f'/api/v1/admin/users/{user_id}/toggle-active').status_code,200)
        self.assertEqual(other.get('/api/v1/auth/me').status_code,401)
        self.owner.post(f'/api/v1/admin/users/{user_id}/toggle-active')
        self.assertEqual(other.get('/api/v1/auth/me').status_code,401)
        self.assertEqual(self.owner.post(f'/api/v1/admin/users/{self.owner_id}/toggle-active').status_code,403)

    def test_readonly_cannot_mutate(self):
        reader,_,_=self.invite('readonly')
        self.assertEqual(reader.post('/api/v1/datasets/sample').status_code,403)
        self.assertEqual(reader.post('/api/v1/brokers/kite/credentials',json={'api_key':'mock-key','api_secret':'mock-secret'}).status_code,403)

    def test_secrets_encrypted_and_validation_redacted(self):
        secret='MOCK-SECRET-NEVER-A-REAL-CREDENTIAL'
        response=self.owner.post('/api/v1/brokers/kite/credentials',json={'api_key':'mock-key','api_secret':secret})
        self.assertEqual(response.status_code,200)
        with SessionLocal() as db:
            account=db.scalar(select(BrokerAccount))
            self.assertNotIn(secret,account.encrypted_credentials)
            self.assertEqual(decrypt(account.encrypted_credentials)['api_secret'],secret)
        self.assertNotIn(secret,self.owner.get('/api/v1/brokers/kite').text)
        self.assertNotIn(secret,self.owner.get('/api/v1/audit').text)
        response=self.owner.post('/api/v1/brokers/kite/credentials',json={'api_key':'!invalid-secret!','api_secret':secret,'unexpected':secret})
        self.assertEqual(response.status_code,422)
        self.assertNotIn(secret,response.text)
        self.assertNotIn('!invalid-secret!',response.text)

    def test_broker_callback_replay_and_expiry(self):
        from urllib.parse import urlsplit,parse_qs
        self.owner.post('/api/v1/brokers/kite/credentials',json={'api_key':'mock-key','api_secret':'mock-secret'})
        url=self.owner.post('/api/v1/brokers/kite/login').json()['login_url']
        state=parse_qs(parse_qs(urlsplit(url).query)['redirect_params'][0])['state'][0]
        with patch('backend.app.main.KiteDataAdapter') as adapter:
            adapter.return_value.client.generate_session.return_value={'access_token':'mock-access-token','user_id':'TEST001'}
            response=self.owner.get('/api/v1/brokers/kite/callback',params={'state':state,'request_token':'mock-request'},follow_redirects=False)
            self.assertEqual(response.status_code,303)
            self.assertEqual(adapter.return_value.client.generate_session.call_count,1)
            self.assertEqual(self.owner.get('/api/v1/brokers/kite/callback',params={'state':state,'request_token':'mock-request'}).status_code,400)
            adapter.return_value.profile.side_effect=TokenException('sensitive upstream text')
            response=self.owner.post('/api/v1/brokers/kite/verify')
            self.assertEqual(response.status_code,409)
            self.assertNotIn('sensitive upstream text',response.text)
        self.assertFalse(self.owner.get('/api/v1/brokers/kite').json()['connected'])

    def test_sample_idempotent_and_runs_reproducible(self):
        dataset=self.sample()
        self.assertEqual(self.sample(),dataset)
        body={'dataset_id':dataset,'config':StrategyConfig().model_dump()}
        first=self.owner.post('/api/v1/research/runs',json=body)
        second=self.owner.post('/api/v1/research/runs',json=body)
        self.assertEqual(first.status_code,200,first.text)
        self.assertEqual(first.json()['result'],second.json()['result'])
        self.assertGreater(first.json()['result']['metrics']['total_trades'],0)
        export=self.owner.get(f"/api/v1/research/runs/{first.json()['id']}/export")
        self.assertIn('text/csv',export.headers['content-type'])
        self.assertIn('entry_time,exit_time',export.text)

    def test_version_immutability_and_pinning(self):
        cfg=StrategyConfig().model_dump()
        original=self.owner.post('/api/v1/strategies',json={'name':'Original','config':cfg}).json()
        changed={**cfg,'fast':5}
        revision=self.owner.post('/api/v1/strategies',json={'name':'Original','config':changed,'parent_id':original['id']}).json()
        self.assertEqual(revision['version'],2)
        strategies=self.owner.get('/api/v1/strategies').json()
        self.assertEqual(next(x for x in strategies if x['id']==original['id'])['config'],cfg)
        self.assertEqual(self.owner.post('/api/v1/research/runs',json={'dataset_id':self.sample(),'config':changed,'strategy_version_id':original['id']}).status_code,409)

    def test_live_orders_fail_closed(self):
        self.assertEqual(self.owner.post('/api/v1/execution/orders',json={'quantity':1}).status_code,403)

    def test_history_validation(self):
        response=self.owner.post('/api/v1/datasets/kite',json={'start':'2026-01-01','end':'2026-03-01','interval':'5minute'})
        self.assertEqual(response.status_code,422)

    def test_mock_history_import_is_private_and_labeled(self):
        self.owner.post('/api/v1/brokers/kite/credentials',json={'api_key':'mock-key','api_secret':'mock-secret'})
        with SessionLocal() as db:
            db.scalar(select(BrokerAccount)).connected=True
            db.commit()
        with patch('backend.app.main.KiteDataAdapter') as adapter:
            adapter.return_value.historical.return_value=sample_bars()[:100]
            response=self.owner.post('/api/v1/datasets/kite',json={'start':'2026-01-05','end':'2026-01-06','interval':'5minute'})
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()['source'],'kite_historical')
            self.assertEqual(response.json()['count'],100)
            adapter.return_value.historical.assert_called_once()
        other,_,_=self.invite()
        self.assertEqual(other.get('/api/v1/datasets/'+response.json()['id']).status_code,404)

    def test_daily_history_allows_longer_ranges(self):
        # No broker is configured, so a valid long daily range reaches the connection guard.
        response=self.owner.post('/api/v1/datasets/kite',json={'start':'2025-01-01','end':'2026-01-01','interval':'day'})
        self.assertEqual(response.status_code,409)


class Quant(unittest.TestCase):
    def test_indicator_reference_values(self):
        self.assertEqual(ema([1,2,3,4,5],3),[None,None,2,3,4])
        self.assertEqual(rsi([1,2,3,4,5],2)[2:],[100,100,100])
        self.assertEqual(rsi([5,4,3,2,1],2)[2:],[0,0,0])
        self.assertEqual(rsi([3]*5,2)[2:],[50,50,50])

    def test_no_lookahead(self):
        bars=sample_bars()[:150]
        cfg=StrategyConfig().model_dump()
        original=run_study(copy.deepcopy(bars),cfg)
        modified=copy.deepcopy(bars)
        for bar in modified[100:]:
            for key in ('open','high','low','close'):bar[key]*=2
        altered=run_study(modified,cfg)
        cutoff=bars[100]['time']
        for key in ('fast','slow','rsi'):
            self.assertEqual([x for x in original['indicators'][key] if x['time']<cutoff],[x for x in altered['indicators'][key] if x['time']<cutoff])
        for result in (original,altered):
            for signal in result['signals']:
                for key in ('forward_points','mfe_points','mae_points'):signal.pop(key)
        self.assertEqual([x for x in original['signals'] if x['time']<cutoff],[x for x in altered['signals'] if x['time']<cutoff])

    def test_next_open_fills_and_decimal_costs(self):
        class Fixture:
            def decision(self,i,values,in_position,config):return ('BUY','fixture') if i==3 else ('EXIT','fixture') if i==7 else (None,'')
        REGISTRY['fixture']=Fixture()
        bars=sample_bars()[:80]
        cfg={**StrategyConfig().model_dump(),'kind':'fixture','stop_points':0,'target_points':0,'slippage_points':0.1,'round_trip_cost_points':0.2}
        try:result=run_study(bars,cfg)
        finally:REGISTRY.pop('fixture')
        trade=result['trades'][0]
        self.assertEqual(trade['entry_time'],bars[4]['time'])
        self.assertEqual(trade['exit_time'],bars[8]['time'])
        from decimal import Decimal
        expected=Decimal(str(bars[8]['open']))-Decimal(str(bars[4]['open']))-Decimal('0.4')
        self.assertEqual(Decimal(trade['net_points']),expected)
        self.assertEqual(Decimal(result['metrics']['net_points']),expected)

    def test_invalid_candles_rejected(self):
        for mutation in ('duplicate','nan','bounds'):
            bars=sample_bars()[:80]
            if mutation=='duplicate':bars[1]['time']=bars[0]['time']
            if mutation=='nan':bars[1]['high']=float('nan')
            if mutation=='bounds':bars[1]['high']=1
            with self.assertRaises(ValueError):validate_bars(bars)

    def test_csv_needs_timezone(self):
        with self.assertRaises(ValueError):parse_csv('time,open,high,low,close\n2026-01-05T09:15:00,1,2,1,2')


def tearDownModule():
    engine.dispose()
    TEMP.cleanup()


if __name__=='__main__':unittest.main(verbosity=2)
