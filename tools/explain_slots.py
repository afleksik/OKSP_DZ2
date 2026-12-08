"""Capture the original slot SQL with parameters and its actual read-only plan."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import sys

sys.path.insert(0,'/srv')
from app import app, db, queries


class Capture:
    def execute(self, sql, params):
        self.sql=sql; self.params=params
        return self
    def fetchall(self): return []


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--service-id',type=int,default=1)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    capture=Capture(); today=date.today()
    queries.free_slots(capture,procedure_id=args.service_id,
                       date_from=today,date_to=today+timedelta(days=120))
    with app.app_context():
        conn=db.connection()
        conn.execute('SET LOCAL statement_timeout = 30000')
        plan=conn.execute('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) '+capture.sql,
                          capture.params).fetchone()['QUERY PLAN']
        counts={table:conn.execute(f'SELECT count(*) AS n FROM {table}').fetchone()['n']
                for table in ('accounts','medics','procedures','medic_procedures','time_slots','visits')}
        conn.rollback();db.release()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps({'sql':capture.sql,'params':capture.params,
      'counts':counts,'plan':plan,'note':'Original SQL, no index or query rewrite applied'},
      default=str,ensure_ascii=False,indent=2)+'\n')
    print('Actual SQL plan saved',args.out)


if __name__=='__main__':main()
