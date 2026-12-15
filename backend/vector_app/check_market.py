"""Read-only local Alpaca connectivity check. Never prints credentials."""
import argparse
import asyncio
import json
import os

from .alpaca import Alpaca, AlpacaStream
from .local_config import load_local_env
from .providers import ProviderError
from .store import symbol


async def check(args):
    provider=Alpaca(os.environ.get("ALPACA_API_KEY_ID",""),os.environ.get("ALPACA_API_SECRET_KEY",""))
    ticker=symbol(args.symbol)
    try:
        quote=await provider.quote(ticker)
        print(json.dumps({"snapshot":quote},indent=2))
        if not quote.get("price") or not quote.get("event_time"):
            print("No timestamped trade returned for this symbol.")
            return 1
        if args.history:
            history=await provider.history(ticker)
            lines=history.splitlines()
            print(json.dumps({"history_rows":len(lines)-1,"last_row":lines[-1],"source":provider.source}))
        if args.stream_seconds:
            event=asyncio.get_running_loop().create_future()
            def on_trade(q):
                if not event.done():
                    event.set_result(q)
            stream=AlpacaStream(provider,on_trade)
            stream.set_symbols({ticker})
            stream.start()
            try:
                q=await asyncio.wait_for(event,args.stream_seconds)
                print(json.dumps({"stream_trade":q},indent=2))
            except TimeoutError:
                print(json.dumps({"stream_state":stream.state,"trade_received":False,
                    "note":"No trade received in the time window. Check session hours and credentials."}))
                return 2
            finally:
                await stream.stop()
        return 0
    except ProviderError as exc:
        print(str(exc))
        return 1


def main():
    load_local_env()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbol",nargs="?",default="AAPL")
    parser.add_argument("--history",action="store_true",help="also request historical IEX bars")
    parser.add_argument("--stream-seconds",type=int,default=0,choices=range(0,61),metavar="0-60")
    args=parser.parse_args()
    try:
        raise SystemExit(asyncio.run(check(args)))
    except ValueError as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
