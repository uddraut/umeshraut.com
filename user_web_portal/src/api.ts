export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {method, credentials:'same-origin', headers:{'Content-Type':'application/json', 'X-UMEX-Request':'1'}, body:body === undefined ? undefined : JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Please try again.');
  return data as T;
}
export type User = {id:string;umex_id:string;name:string;email:string;role:string;active:boolean};
export type Bar = {time:number;open:number;high:number;low:number;close:number};
export type Dataset = {id:string;name:string;source:string;interval:string;count:number;start:number;end:number;content_hash:string;bars?:Bar[]};
export type Config = {kind:'ema_cross'|'rsi_reversion';fast:number;slow:number;rsi_period:number;rsi_entry:number;rsi_exit:number;slippage_points:number;round_trip_cost_points:number;stop_points:number;target_points:number;forward_bars:number};
export type Metrics = {net_points:string;gross_points:string;total_trades:number;winning_trades:number;losing_trades:number;win_rate:number|null;max_drawdown_points:string;profit_factor:string|null;expectancy_points:string|null;signal_count:number};
export type Signal = {time:number;action:string;price:string;reason:string;forward_points:string|null;mfe_points:string|null;mae_points:string|null};
export type Trade = {entry_time:number;exit_time:number;entry_price:string;exit_price:string;net_points:string;gross_points:string;reason:string;bars_held:number;mfe_points:string;mae_points:string};
export type Point = {time:number;value:number};
export type Run = {id:string;name:string;dataset_id:string;config:Config;created_at:string;result:{source:string;dataset_name:string;metrics:Metrics;trades:Trade[];signals:Signal[];equity:Point[];indicators:Record<string,Point[]>;assumptions:string[];engine_version:string;data_hash:string;config_hash:string}};
export type RunSummary = Omit<Run,'result'> & {metrics:Metrics;source:string};
export type Strategy = {id:string;name:string;family_id:string;version:number;config:Config;config_hash:string;created_at:string};
export type Broker = {configured:boolean;connected:boolean;connected_at:string|null;broker_user_id:string|null;callback_url:string;note:string};
export const DEFAULT_CONFIG:Config = {kind:'ema_cross',fast:9,slow:21,rsi_period:14,rsi_entry:30,rsi_exit:60,slippage_points:0.5,round_trip_cost_points:1,stop_points:80,target_points:160,forward_bars:5};
export const sourceLabel = (source:string) => source === 'synthetic' ? 'SYNTHETIC SAMPLE' : source === 'kite_historical' ? 'KITE HISTORICAL' : 'CSV · UNVERIFIED';
export const dateTime = (value:number|string) => new Date(typeof value === 'number' ? value*1000 : value).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',hour12:false});
export const number = (value:number|string|null|undefined, digits=2) => value == null ? '—' : Number(value).toLocaleString('en-IN',{minimumFractionDigits:digits,maximumFractionDigits:digits});
