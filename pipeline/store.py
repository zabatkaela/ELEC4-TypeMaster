from pipeline.base import PipelineStage

class Store(PipelineStage):
    name = 'Store'
    def run(self, c):
        row, result, db = c['row'], c['result'], c['db']
        fields = ('seconds','wpm','gross_wpm','accuracy','correct','incorrect','total')
        cur = db.execute('''INSERT INTO test_results(session_id,user_id,level,mode,duration,seconds,wpm,gross_wpm,accuracy,correct,incorrect,total)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''', (c['token'],c['user_id'],row['level'],row['mode'],row['duration'],*(result[k] for k in fields)))
        result['id'] = cur.lastrowid
        db.executemany('INSERT INTO character_errors(result_id,character,count) VALUES(?,?,?)',
                       [(cur.lastrowid,ch,count) for ch,count in result['errors'].items()])
        db.execute('UPDATE typing_sessions SET finished=1 WHERE id=?',(c['token'],))
        return c
