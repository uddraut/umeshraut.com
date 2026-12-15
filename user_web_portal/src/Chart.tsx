import { useEffect, useRef } from 'react';
import { createChart, CandlestickSeries, LineSeries, AreaSeries, ColorType, createSeriesMarkers, type UTCTimestamp, type Time, type TickMarkType } from 'lightweight-charts';
import type { Bar, Run } from './api';

export function PriceChart({bars, run, equity = false}:{bars:Bar[];run:Run|null;equity?:boolean}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, {height:equity ? 220 : 360, autoSize:true, layout:{background:{type:ColorType.Solid,color:'#111722'},textColor:'#8f9db2',fontFamily:'Segoe UI, sans-serif',fontSize:12,attributionLogo:true},grid:{vertLines:{color:'#1a2331'},horzLines:{color:'#1d2634'}},rightPriceScale:{borderColor:'#293343'},timeScale:{borderColor:'#293343',timeVisible:true,secondsVisible:false},localization:{timeFormatter:(time:number)=>new Date(time*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',hour12:false})}});
    if (equity && run) {
      chart.addSeries(AreaSeries,{lineColor:'#49d8b0',topColor:'#49d8b033',bottomColor:'#49d8b000',lineWidth:2}).setData(run.result.equity.map(p=>({...p,time:p.time as UTCTimestamp})));
    } else {
      const series = chart.addSeries(CandlestickSeries,{upColor:'#42d3ab',downColor:'#f07889',borderVisible:false,wickUpColor:'#42d3ab',wickDownColor:'#f07889'});
      series.setData(bars.map(b=>({...b,time:b.time as UTCTimestamp})));
      if (run) {
        if (run.config.kind === 'ema_cross') {
          for (const [key,color] of [['fast','#7bb4ff'],['slow','#d6aa69']]) chart.addSeries(LineSeries,{color,lineWidth:1,priceLineVisible:false,lastValueVisible:false}).setData(run.result.indicators[key].map(p=>({...p,time:p.time as UTCTimestamp})));
        }
        createSeriesMarkers(series,run.result.signals.map(signal=>({time:signal.time as UTCTimestamp,position:signal.action==='BUY'?'belowBar' as const:'aboveBar' as const,color:signal.action==='BUY'?'#69e7bc':'#f39da9',shape:signal.action==='BUY'?'arrowUp' as const:'arrowDown' as const,text:signal.action==='BUY'?'L':'X'})));
      }
    }
    chart.applyOptions({timeScale:{tickMarkFormatter:(time:Time,type:TickMarkType)=>{
      if(typeof time!=='number')return String(time);
      const date=new Date(time*1000);
      const options:Intl.DateTimeFormatOptions = type===0?{year:'numeric'}:type===1?{month:'short'}:type===2?{day:'2-digit'}:{hour:'2-digit',minute:'2-digit',hour12:false};
      return date.toLocaleString('en-IN',{...options,timeZone:'Asia/Kolkata'});
    }}});
    chart.timeScale().fitContent();
    return () => chart.remove();
  },[bars,run,equity]);
  return <div ref={ref} className="chart" style={{height:equity?220:360}} aria-label={equity?'Cumulative simulated net points':'NIFTY historical candlestick chart'} />;
}
