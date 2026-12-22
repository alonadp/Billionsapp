"""gen.py slug... : черновики позиций каталога параллельно (до 4), без повтора уже готовых; FORCE=1 — перерисовать"""
import sys, os, asyncio, logging, time; sys.path.insert(0,'/home/user/Billionsapp')
from pathlib import Path
from roombot import catalog, items
from roombot.config import Settings
from roombot.pipeline import RoomPipeline
from roombot.providers.fal import FalProvider
from roombot.storage import Store
logging.basicConfig(level=logging.INFO, format='%(message)s'); logging.getLogger('httpx').setLevel(logging.WARNING)
D=Path('/tmp/claude-0/s/409149731919/scratchpad/art')
s=Settings(bot_token='x',allowed_user_ids=frozenset({1}),provider='fal',fal_key='proxy-injected',data_dir=D,max_attempts=int(os.getenv('TRIES','2')))
def make(): return RoomPipeline(FalProvider('proxy-injected',s.fal_model,model_final=s.fal_model_final),s,Store(D))
paid=[0]
def charge(): paid[0]+=1
async def main(slugs):
    p=make(); sem=asyncio.Semaphore(4); done=p.plan()
    async def one(x):
        async with sem:
            t=time.time()
            try: r=await p.make_entry(x,charge); print('OK',x,r.id,round(time.time()-t),flush=True)
            except Exception as e: print('FAIL',x,type(e).__name__,e,flush=True)
    await asyncio.gather(*(one(x) for x in slugs if os.getenv('FORCE') or x not in done)); print('paid calls',paid[0])
if __name__=='__main__': asyncio.run(main(sys.argv[1:]))
