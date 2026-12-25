"""Run against a disposable loopback PostgreSQL server. Creates uniquely named databases."""
import base64
import concurrent.futures
import datetime
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1]
DLL = ROOT / 'server/Nexus.Api/bin/Debug/net8.0/Nexus.Api.dll'
assert os.environ['PGHOST'] in ('127.0.0.1', 'localhost')
db = 'nexus_test_' + uuid.uuid4().hex
env = dict(os.environ, OperatorId='fixture', DataClass='synthetic', OperatorTimezone='Asia/Riyadh')
for name, role in [('planner','operator'), ('dispatcher','operator'), ('observer','reader'), ('sensor','driver')]:
    env[f'Accounts__{name}__Role'] = role
    env[f'Accounts__{name}__Password'] = uuid.uuid4().hex
env['Accounts__sensor__DriverId'] = 'd'
port = int(os.environ.get('PGPORT', '5432'))
def configure(name):
    env['ConnectionStrings__Operations'] = (f"Host=127.0.0.1;Port={port};Database={name};"
        f"Username={os.environ['PGUSER']};Password={os.environ['PGPASSWORD']};Timezone=UTC")

def call(*args, **kwargs):
    return subprocess.run(args, check=True, env=env, **kwargs)

def sql(query, name=None):
    result = call('psql','-XAt','-v','ON_ERROR_STOP=1','-d',name or db,'-c',query,
                  text=True,capture_output=True)
    return result.stdout.strip()

def run_api(*args):
    return call('dotnet',str(DLL),*args)

def request(path, body=None, role='planner', key=None, status=200):
    headers = {'Content-Type':'application/json','Idempotency-Key':str(key or uuid.uuid4())}
    if role:
        cred = role + ':' + env[f'Accounts__{role}__Password']
        headers['Authorization'] = 'Basic ' + base64.b64encode(cred.encode()).decode()
    req = urllib.request.Request(base+path,headers=headers,data=None if body is None else json.dumps(body).encode())
    try:
        response=urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as error:
        response=error
    with response:
        text=response.read().decode()
        if isinstance(status, tuple):
            assert response.status in status,(path,response.status,status,text)
            return response.status, json.loads(text)
        assert response.status==status,(path,response.status,status,text)
        return json.loads(text) if text else None

def digest(name):
    tables=sql("SELECT tablename FROM pg_tables WHERE schemaname='ops' ORDER BY tablename",name).splitlines()
    return {t:sql(f"SELECT md5(coalesce(string_agg(to_jsonb(r)::text,'' ORDER BY to_jsonb(r)::text),'')) FROM ops.{t} r",name) for t in tables}

def verify_assignment_parity():
    reference=json.loads(pathlib.Path(os.environ['NEXUS_POLICY_REFERENCE']).read_text())
    scenarios=json.loads((ROOT/'tests/assignment-parity.json').read_text())
    for index,case in enumerate(scenarios):
        order_id=f'parity-{index}'
        rows=json.dumps(case['drivers']).replace("'","''")
        sql("UPDATE ops.driver SET active=false")
        sql(f"""INSERT INTO ops.driver(id,code,name,vehicle,active,status,point,last_ping,created_at,updated_at,
                performance_score,rating)
            SELECT '{index}-'||id,'{index}-'||id,id,'motorcycle',coalesce(active,true),coalesce(status,'idle'),
            CASE WHEN lng IS NOT NULL THEN ops.point(lng,0) END,now()-make_interval(secs=>coalesce(age,5)),
            now(),now(),coalesce(performance,75),coalesce(rating,4.5)
            FROM jsonb_to_recordset('{rows}'::jsonb) AS x(id text,lng float8,active boolean,status text,
                age int,performance float8,rating float8)""")
        destination="NULL" if case.get('destination',1) is None else "ops.point(1,0)"
        sql(f"""UPDATE ops.warehouse SET active={'true' if case.get('warehouseActive',True) else 'false'} WHERE id='w';
            INSERT INTO ops.delivery(id,code,vendor,address,warehouse_id,destination,priority,status,created_at,updated_at)
            VALUES('{order_id}','{order_id}','fixture','fixture','w',{destination},'normal','pending',now(),now())""")
        data={'driverId':f"{index}-{case['manual']}"} if 'manual' in case else {}
        expected=reference[case['case']]
        reply=request('/v1/orders/'+order_id+'/dispatch',data,status=200 if expected else 409)
        if expected:
            choice=reply['assignment']
            assert choice['driverId']==f"{index}-{case['expected']}",(case['case'],choice['driverId'])
            assert choice['baseEta']==expected['eta'] and choice['score']==case.get('canonicalScore',expected['score']),case['case']
            for factor,value in expected['breakdown'].items():
                assert abs(choice['breakdown'][factor]-value)<1e-9,(case['case'],factor)
        else:
            assert sql(f"SELECT status FROM ops.delivery WHERE id='{order_id}'")=='pending'
    print(f'PASS {len(scenarios)} provider-backed legacy assignment parity cases')

scratch=pathlib.Path(tempfile.mkdtemp(prefix='nexus-pg-'))
process=None
created=[]
try:
    for name in (db,db+'_restore',db+'_legacy',db+'_operational'):
        call('createdb',name)
        created.append(name)
    configure(db)
    run_api('migrate')
    run_api('migrate')
    assert sql("SELECT count(*) FROM ops.delivery")=='0'
    # Import a file exported from the real legacy provider by the calling fixture.
    snapshot=pathlib.Path(os.environ['NEXUS_LEGACY_SNAPSHOT'])
    stale=json.loads(snapshot.read_text(encoding='utf-8-sig'))
    row=next(r for r in stale['tables']['orders'] if r['id']=='a')
    row.update(driverId='d',assignedAt='2025-01-02T00:00:00Z',baseEtaMinutes=37)
    stale_path=scratch/'stale.json'
    stale_path.write_text(json.dumps(stale),encoding='utf-8')
    cleared="SELECT driver_id IS NULL AND assigned_at IS NULL AND eta_minutes IS NULL FROM ops.delivery WHERE id='a'"
    checks={}
    for mode in ('upgrade','import'):
        name=db+'_'+mode
        call('createdb',name)
        created.append(name)
        configure(name)
        run_api('migrate')
        if mode=='upgrade':
            # Reconstruct the preceding schema on an empty disposable target only.
            if sql("SELECT to_regclass('ops.pending_history') IS NOT NULL",name)=='t':
                sql("""ALTER TABLE ops.delivery DROP CONSTRAINT pending_unassigned;
                    DROP TABLE ops.pending_history;
                    DELETE FROM "__EFMigrationsHistory" WHERE "MigrationId" LIKE '%_PendingIntegrity'""",name)
            run_api('import',str(snapshot))
            sql("""UPDATE ops.delivery SET driver_id='d',assigned_at='2025-01-02T00:00:00Z',
                eta_minutes=37 WHERE id='a'""",name)
            run_api('migrate')
        else:
            run_api('import',str(stale_path))
            assert json.loads(sql("SELECT original FROM ops.import_record WHERE source_table='orders' AND source_id='a'",name))==row
        checks[mode]=sql(cleared,name)=='t'
    assert all(checks.values()),checks
    assert sql("SELECT eta_minutes FROM ops.pending_history WHERE order_id='a'",db+'_upgrade')=='37'
    print('PASS pending upgrade and archived legacy import',flush=True)
    configure(db)
    assert sql("""SELECT format_type(atttypid,atttypmod) FROM pg_attribute
        WHERE attrelid='ops.driver'::regclass AND attname='point'""")=='geography(Point,4326)'
    configure(db+'_operational')
    operational=dict(env,DataClass='operational')
    subprocess.run(['dotnet',str(DLL),'migrate'],env=operational,check=True)
    denied=subprocess.run(['dotnet',str(DLL),'import',str(snapshot)],env=operational,capture_output=True)
    assert denied.returncode and b'Snapshot identity or version mismatch' in denied.stderr
    assert sql("SELECT count(*) FROM ops.import_record",db+'_operational')=='0'
    configure(db)
    isolation_env=dict(env,DataClass='operational')
    assert subprocess.run(['dotnet',str(DLL),'import',str(snapshot)],env=isolation_env,
                          capture_output=True).returncode!=0
    assert sql("SELECT count(*) FROM ops.import_record")=='0'
    invalid=json.loads(snapshot.read_text(encoding='utf-8-sig'))
    invalid['tables']['orders'][0]['customerLng']=181
    invalid_path=scratch/'invalid-coordinate.json'
    invalid_path.write_text(json.dumps(invalid),encoding='utf-8')
    rejected=subprocess.run(['dotnet',str(DLL),'import',str(invalid_path)],env=env,capture_output=True)
    assert rejected.returncode!=0 and b'invalid coordinate pair' in rejected.stderr
    for table in ('warehouse','driver','delivery','import_record','import_baseline'):
        assert sql('SELECT count(*) FROM ops.'+table)=='0'
    run_api('import',str(snapshot))
    contents=json.loads(snapshot.read_text(encoding='utf-8-sig'))
    assert int(sql("SELECT count(*) FROM ops.import_record"))==sum(map(len,contents['tables'].values()))
    archived=json.loads(sql("""SELECT coalesce(jsonb_agg(jsonb_build_array(source_table,source_id,original)), '[]')
        FROM ops.import_record"""))
    assert {(table,key):row for table,key,row in archived}=={
        (table,row['id']):row for table,rows in contents['tables'].items() for row in rows}
    for table,target in [('warehouses','warehouse'),('drivers','driver'),('orders','delivery'),('alerts','alert')]:
        assert sql(f'SELECT id FROM ops.{target} ORDER BY id').splitlines()==sorted(x['id'] for x in contents['tables'][table])
    assert sql("SELECT warehouse_id || ':' || status FROM ops.delivery WHERE id='a'")=='w:pending'
    assert sql("SELECT ST_X(destination::geometry)||':'||ST_Y(destination::geometry) FROM ops.delivery WHERE id='a'")=='1:0'
    assert sql("""SELECT warehouse_id || ':' || driver_id || ':' || status || ':' ||
        ST_X(destination::geometry) || ':' || ST_Y(destination::geometry) FROM ops.delivery
        WHERE id='history' AND delivered_at='2025-01-02T03:04:05Z'""")=='w:d:delivered:44.25:-12.5'
    for record in contents['tables']['orders']:
        expected=datetime.datetime.fromisoformat(record['createdAt'].replace('Z','+00:00'))
        actual=datetime.datetime.fromisoformat(sql("SELECT created_at FROM ops.delivery WHERE id='"+record['id']+"'"))
        assert actual==expected
    archive=scratch/'backup.dump'
    call('pg_dump','-Fc','-f',str(archive),db)
    call('pg_restore','--exit-on-error','-d',db+'_restore',str(archive))
    assert digest(db)==digest(db+'_restore')
    configure(db+'_restore')
    run_api('fence-rollback')
    assert sql('SELECT writable FROM ops.deployment',db+'_restore')=='f'
    fenced=subprocess.run(['psql','-X','-v','ON_ERROR_STOP=1','-d',db+'_restore','-c',
        "UPDATE ops.driver SET name='forbidden' WHERE id='d'"],env=env,capture_output=True,text=True)
    assert fenced.returncode!=0 and 'Database fenced' in fenced.stderr
    configure(db+'_legacy')
    run_api('migrate')
    run_api('import',str(snapshot))
    sql("UPDATE ops.driver SET name='corrected' WHERE id='d'",db+'_legacy')
    fence=subprocess.run(['dotnet',str(DLL),'fence-rollback'], env=env, capture_output=True)
    assert fence.returncode!=0 and sql('SELECT writable FROM ops.deployment',db+'_legacy')=='t', 'unrecorded provider write lost at rollback'
    configure(db)
    print('PASS migration, snapshot reconciliation, separate restore and rollback fence',flush=True)
    sql("""INSERT INTO ops.driver(id,code,name,vehicle,active,status,point,last_ping,created_at,updated_at)
        SELECT 'p'||i,'p'||i,'fixture','van',true,'idle',ops.point((i%350)-175,(i%160)-80),now(),now(),now()
        FROM generate_series(1,12000) AS i; ANALYZE ops.driver""")
    plan=sql("EXPLAIN (ANALYZE,FORMAT JSON) SELECT id FROM ops.driver WHERE ST_DWithin(point,ops.point(1,0),500)")
    assert 'driver_point_gist' in plan,plan
    assert sql("SELECT ST_DWithin(ops.point(0,0),ops.point(0.01,0),1000),ST_DWithin(ops.point(0,0),ops.point(0.01,0),1200)")=='f|t'
    sql("DELETE FROM ops.driver WHERE id LIKE 'p%'")
    print('PASS 12000-row GiST plan and metre boundaries',flush=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        base=f'http://127.0.0.1:{sock.getsockname()[1]}'
    env['ASPNETCORE_URLS']=base
    process=subprocess.Popen(['dotnet',str(DLL)],env=env,stdout=subprocess.DEVNULL)
    for _ in range(100):
        try:
            request('/health/ready',role=None)
            break
        except OSError:
            time.sleep(.2)
    request('/v1/orders',role=None,status=401)
    assert [d['id'] for d in request('/v1/drivers?lng=0&lat=0&radiusMetres=1000')]==['d']
    assert request('/v1/drivers?lng=1&lat=0&radiusMetres=1000')==[]
    request('/v1/drivers?lng=0&lat=0',status=400)
    request('/v1/orders/a/dispatch',{},role='observer',status=403)
    now=datetime.datetime.now(datetime.timezone.utc)
    ping=dict(lat=0,lng=0,speed=0,heading=0,occurredAt=(now-datetime.timedelta(seconds=2)).isoformat())
    request('/v1/drivers/not-owner/telemetry',ping,role='sensor',status=403)
    # Stale positions cannot reserve a driver.
    sql("UPDATE ops.driver SET last_ping=now()-interval '1 hour'")
    stale_key=uuid.uuid4()
    pending=request('/v1/orders/a/dispatch',{},key=stale_key,status=409)
    request('/v1/orders/a/dispatch',{},status=409)
    pending_alerts = [alert for alert in request('/v1/alerts') if alert['orderId']=='a'
                      and alert['type']=='dispatch_blocked' and not alert['isResolved']]
    ping_key=uuid.uuid4()
    result=request('/v1/drivers/d/telemetry',ping,role='sensor',key=ping_key)
    assert result['applied'] and request('/v1/drivers/d/telemetry',ping,role='sensor',key=ping_key)==result
    assert request('/v1/orders/a/dispatch',{},key=stale_key,status=409)==pending
    late=dict(ping,lng=20,occurredAt=(now-datetime.timedelta(minutes=10)).isoformat())
    assert not request('/v1/drivers/d/telemetry',late,role='sensor')['applied']
    request('/v1/drivers/d/telemetry',dict(ping,lat=95),role='sensor',status=400)
    for required in ('lat','lng','occurredAt','speed','heading'):
        incomplete={name:value for name,value in ping.items() if name!=required}
        request('/v1/drivers/d/telemetry',incomplete,role='sensor',status=400)
    assert sql("SELECT ST_X(point::geometry) FROM ops.driver WHERE id='d'")=='0'
    new=dict(orderCode='test',vendorName='fixture',customerAddress='fixture',pickupWarehouseId='w',customerLat=0,customerLng=1)
    key=uuid.uuid4()
    for required in ('customerLat','customerLng'):
        incomplete={name:value for name,value in new.items() if name!=required}
        request('/v1/orders',incomplete,status=400)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:request('/v1/orders',new,key=key),range(2)))
    assert results[0]==results[1]
    request('/v1/orders',dict(new,customerLat=1),key=key,status=409)
    other=request('/v1/orders',dict(new,orderCode='second-actor'),role='dispatcher',key=key)
    assert other['id']!=results[0]['id']
    id=results[0]['id']
    for resource in ('orders','drivers','warehouses','alerts','kpis'):
        request('/v1/'+resource,role='observer')
    sql("""CREATE FUNCTION ops.fixture_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        RAISE EXCEPTION 'fixture failure'; END $$; CREATE TRIGGER fixture_fail BEFORE INSERT ON ops.event
        FOR EACH ROW EXECUTE FUNCTION ops.fixture_fail()""")
    key=uuid.uuid4()
    request('/v1/orders/'+id+'/dispatch',{},key=key,status=503)
    assert sql("SELECT status FROM ops.driver WHERE id='d'")=='idle'
    assert sql('SELECT count(*) FROM ops.decision')=='0'
    sql('DROP TRIGGER fixture_fail ON ops.event')
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        attempts=list(pool.map(lambda _:request('/v1/orders/'+id+'/dispatch',{},key=key),range(2)))
    assert attempts[0]==attempts[1]
    request('/v1/orders/b/dispatch',{},status=409)
    assert sql('SELECT count(*) FROM ops.decision')=='1'
    for action in ('accept','pickup','complete'):
        transition=request('/v1/orders/'+id+'/events',dict(action=action),role='sensor')
        if action=='pickup':
            assert sql("SELECT status FROM ops.driver WHERE id='d'")=='delivering'
    assert request('/v1/orders/'+id+'/dispatch',{},key=key)==attempts[0]
    request('/v1/orders/'+id+'/dispatch',{},status=409)
    assert sql('SELECT count(*) FROM ops.outcome')=='1'
    events=request('/v1/events?after=0',role='observer')
    assert len({e['event_id'] for e in events})==len(events)
    stream=[e for e in events if e['entity_id']==id]
    assert [e['kind'] for e in stream]==['created','offered','accept','pickup','complete']
    assert [e['version'] for e in stream]==list(range(1,6))
    assert request('/v1/events?after='+str(events[-2]['cursor']))==events[-1:]
    start = threading.Barrier(2)
    def compete(order):
        start.wait(timeout=10)
        status, result = request('/v1/orders/'+order+'/dispatch', {}, status=(200,409))
        return order, status, result
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        races = list(pool.map(compete, ('a','b')))
    assert sorted(status for _,status,_ in races)==[200,409],races
    for order,status,race_result in races:
        state=sql(f"SELECT status || ':' || coalesce(driver_id,'') FROM ops.delivery WHERE id='{order}'")
        assert state==('offered:d' if status==200 else 'pending:'),(order,state,race_result)
    assert sql("SELECT count(*) FROM ops.offer WHERE state='open'")=='1'
    winner=next(order for order,status,_ in races if status==200)
    loser=next(order for order,status,_ in races if status==409)
    request('/v1/orders/'+winner+'/events',{'action':'expire'},status=409)
    sql("UPDATE ops.offer SET expires_at=now()-interval '1 second' WHERE state='open'")
    request('/v1/orders/'+winner+'/events',{'action':'accept'},role='sensor',status=409)
    request('/v1/orders/'+winner+'/events',{'action':'expire'})
    expired_clear = sql(f"""SELECT assigned_at IS NULL AND eta_minutes IS NULL AND driver_id IS NULL
        FROM ops.delivery WHERE id='{winner}'""") == 't'
    assert sql(f"SELECT status FROM ops.delivery WHERE id='{winner}'")=='pending'
    request('/v1/orders/'+loser+'/dispatch',{'driverId':'missing'},status=409)
    manual=request('/v1/orders/'+loser+'/dispatch',{'driverId':'d'})
    assert manual['assignment']['driverId']=='d'
    request('/v1/orders/'+loser+'/events',{'action':'reject'},role='sensor')
    rejected_clear = sql(f"""SELECT assigned_at IS NULL AND eta_minutes IS NULL AND driver_id IS NULL
        FROM ops.delivery WHERE id='{loser}'""") == 't'
    assert sql("SELECT status FROM ops.driver WHERE id='d'")=='idle'
    request('/v1/orders/'+loser+'/dispatch',{'driverId':'d'})
    request('/v1/orders/'+loser+'/events',{'action':'accept'},role='sensor')
    request('/v1/orders/'+loser+'/events',{'action':'fail'},role='sensor')
    request('/v1/orders/'+winner+'/events',{'action':'cancel'})
    assert sql("SELECT count(*) FROM ops.outcome")=='3'
    outcome_guard = subprocess.run(['psql','-X','-v','ON_ERROR_STOP=1','-d',db,'-c',
        "BEGIN; UPDATE ops.outcome SET actor='fixture-change'; ROLLBACK;"],
        env=env,capture_output=True,text=True)
    has_switch = sql("""SELECT EXISTS(SELECT FROM information_schema.columns
        WHERE table_schema='ops' AND table_name='deployment' AND column_name='automatic_dispatch')""")=='t'
    for terminal in (winner,loser):
        request('/v1/orders/'+terminal+'/dispatch',{},status=409)
    assert sql("""SELECT count(*) FROM ops.alert WHERE type='dispatch_blocked'
        AND order_id IN ('a','b') AND NOT resolved""")=='0'
    assert sql(f"""SELECT count(*) FROM ops.event WHERE entity_type='driver' AND entity_id='d'
        AND kind='telemetry' AND trace_id='{ping_key}' AND actor='sensor' AND source='driver'""")=='1'
    sql("UPDATE ops.deployment SET automatic_dispatch=false")
    path='/v1/orders/'+other['id']
    paused=request(path+'/dispatch',{},status=409)
    assert paused['error']=='Automatic dispatch paused'
    assert request(path+'/dispatch',{'driverId':'d'})['assignment']['driverId']=='d'
    request(path+'/events',{'action':'cancel'})
    sql("UPDATE ops.deployment SET automatic_dispatch=true")
    assert sql("""SELECT string_agg(kind,',' ORDER BY version) FROM ops.event
        WHERE entity_type='alert' AND entity_id=(SELECT id FROM ops.alert
            WHERE type='dispatch_blocked' AND order_id='a' ORDER BY created_at LIMIT 1)""")=='dispatch_blocked,resolved'
    sql("""INSERT INTO ops.alert(id,type,severity,message,resolved,created_at,updated_at)
        VALUES('contract-alert','vendor_delay','low','Fixture',false,now(),now())""")
    resolved=request('/v1/alerts/contract-alert/resolve',{})
    samples={'reads':{name:request('/v1/'+name,role='observer') for name in
        ('orders','drivers','warehouses','alerts','kpis','events')},
        'writes':{'orders':results[0],'orders/{id}/dispatch':attempts[0],
        'orders/{id}/events':transition,'drivers/{id}/telemetry':result,'alerts/{id}/resolve':resolved}}
    call('node',str(ROOT/'tests/operational-contract.mjs'),input=json.dumps(samples),text=True)
    if '--browser' in sys.argv:
        with socket.socket() as socket_probe:
            socket_probe.bind(('127.0.0.1',0))
            ui_port=socket_probe.getsockname()[1]
        env.update(PORT=str(ui_port),HOSTNAME='127.0.0.1',NEXUS_API_PORT=base.rsplit(':',1)[1],
                   NEXUS_BROWSER_URL=f'http://127.0.0.1:{ui_port}')
        # Only the API process needs database access or account configuration.
        ui_env={k:v for k,v in env.items() if not k.startswith(('Accounts__','PG','ConnectionStrings__'))}
        ui=subprocess.Popen(['node',str(ROOT/'.next/standalone/server.js')],env=ui_env)
        try:
            for _ in range(100):
                try:
                    with socket.create_connection(('127.0.0.1',ui_port),timeout=.5): break
                except OSError: time.sleep(.2)
            call('node',str(ROOT/'tests/operational-browser.mjs'))
            assert sql("SELECT count(*) FROM ops.delivery WHERE code='browser-order' AND status='pending'")=='1'
        finally:
            ui.terminate()
            ui.wait(timeout=15)
    assert subprocess.run(['dotnet',str(DLL),'fence-rollback'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode!=0
    assert sql('SELECT writable FROM ops.deployment')=='t'
    verify_assignment_parity()
    checks = {
        'actionable pending exception': len(pending_alerts)==1 and bool(pending_alerts[0]['recommendedAction']),
        'expired assignment cleared': expired_clear,
        'rejected assignment cleared': rejected_clear,
        'outcome is immutable': outcome_guard.returncode!=0 and 'immutable' in outcome_guard.stderr,
        'automatic dispatch can be paused': has_switch,
    }
    assert all(checks.values()), checks
    print('PASS HTTP access, contention, replay, conflicting payloads, rollback, telemetry, terminal state, outbox and post-import rollback refusal')
finally:
    if process:
        process.terminate()
        process.wait(timeout=15)
    for name in reversed(created):
        call('dropdb','--force',name)
    shutil.rmtree(scratch)
