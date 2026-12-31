
import sqlite3, math
import numpy as np
import pandas as pd

def main():
    d = pd.read_csv("orders_clean.csv", parse_dates=["order_ts"])
    x = d[d.status == "delivered"].copy()
    x["late"] = x.delivery_minutes > 10
    x["on_time"] = ~x.late
    overall_late = x.late.mean()
    x["hour"] = x.order_ts.dt.hour
    x["daypart"] = pd.cut(x.hour, bins=[6,10,14,18,21,23], labels=["Morning","Midday","Afternoon","Evening","Night"]).astype(str)
    x["week"] = ((x.order_ts.dt.day-2)//7)+1
    print("\\nA2 SLA")
    print(f"delivered={len(x)}; on_time_le10={x.on_time.sum()}; compliance_le10={x.on_time.mean():.6%}")
    print(f"on_time_lt10={(x.delivery_minutes<10).sum()}; compliance_lt10={(x.delivery_minutes<10).mean():.6%}; exactly_10={(x.delivery_minutes==10).sum()}")
    print("\\nA3 WEEKLY")
    weekly=x.groupby("week").on_time.agg(["count","sum","mean"])
    print(weekly.to_string(float_format=lambda v:f"{v:.6%}"))
    print("\\nA3 CITY")
    city=x.groupby("city").on_time.agg(["count","sum","mean"])
    print(city.to_string(float_format=lambda v:f"{v:.6%}"))
    con=sqlite3.connect("qc.db")
    d.to_sql("orders_clean",con,if_exists="replace",index=False)
    sqlcity=pd.read_sql_query("""SELECT city,COUNT(*) n,SUM(CASE WHEN delivery_minutes<=10 THEN 1 ELSE 0 END) ot,
    AVG(CASE WHEN delivery_minutes<=10 THEN 1.0 ELSE 0.0 END) comp FROM orders_clean WHERE status='delivered' GROUP BY city ORDER BY city""",con)
    sqlall=pd.read_sql_query("""SELECT COUNT(*) n,SUM(CASE WHEN delivery_minutes<=10 THEN 1 ELSE 0 END) ot,
    AVG(CASE WHEN delivery_minutes<=10 THEN 1.0 ELSE 0.0 END) comp FROM orders_clean WHERE status='delivered'""",con)
    sqlweek=pd.read_sql_query("""SELECT CAST(STRFTIME('%W',order_ts) AS INTEGER)-43 project_week,
    COUNT(*) n,SUM(CASE WHEN delivery_minutes<=10 THEN 1 ELSE 0 END) ot,
    AVG(CASE WHEN delivery_minutes<=10 THEN 1.0 ELSE 0.0 END) comp
    FROM orders_clean WHERE status='delivered' GROUP BY STRFTIME('%W',order_ts) ORDER BY project_week""",con)
    print("\\nA3 SQL-PANDAS CHECK")
    print("SQL weekly:")
    print(sqlweek.to_string(index=False))
    print(sqlall.to_string(index=False)); print(sqlcity.to_string(index=False))
    print("\\nB1 SQL RESULT")
    day_sql=open("sql/03_daypart.sql",encoding="utf-8").read().split(";")[-2].strip()
    print(pd.read_sql_query(day_sql,con).to_string(index=False))
    print("\\nB2 SQL RESULT")
    cluster_sql=open("sql/04_clusters.sql",encoding="utf-8").read().split(";")[-2].strip()
    print(pd.read_sql_query(cluster_sql,con).to_string(index=False))
    print("\\nB1 DAYPART")
    day=x.groupby("daypart",observed=False).agg(orders=("late","size"),late=("late","sum"),compliance=("on_time","mean"))
    print(day.to_string(float_format=lambda v:f"{v:.4%}"))
    print("\\nB2 CLUSTERS")
    cl=x.groupby(["city","cluster"]).agg(orders=("late","size"),late=("late","sum"),compliance=("on_time","mean"),late_rate=("late","mean")).reset_index()
    cl["rank"]=cl.groupby("city").late_rate.rank(method="dense",ascending=False).astype(int)
    print(cl.sort_values(["city","rank"]).to_string(index=False,formatters={"compliance":lambda v:f"{v:.4%}","late_rate":lambda v:f"{v:.4%}"}))
    print("\\nB3 CATEGORY")
    cat=x.groupby("category").agg(orders=("late","size"),late=("late","sum"),compliance=("on_time","mean")).sort_values("compliance")
    print(cat.to_string(float_format=lambda v:f"{v:.4%}"))
    weakest=list(cat.index[:2])
    print("\\nB3 WEAKEST CITY SPLIT")
    print(x[x.category.isin(weakest)].groupby(["category","city"]).on_time.agg(["count","mean"]).to_string(float_format=lambda v:f"{v:.4%}"))
    print("\\nB3 WEAKEST EVENING SPLIT")
    print(x[x.category.isin(weakest)].assign(period=np.where(x[x.category.isin(weakest)].daypart.eq("Evening"),"Evening","Other")).groupby(["category","period"]).on_time.agg(["count","mean"]).to_string(float_format=lambda v:f"{v:.4%}"))
    # segment families
    families=[]
    for name,g in x.groupby("daypart"):
        families.append(("Day-part",name,g))
    for name,g in x.groupby("cluster"):
        families.append(("Cluster",name,g))
    for (cityv,catv),g in x.groupby(["city","category"]):
        families.append(("City × category",f"{cityv} / {catv}",g))
    top=[]
    for fam,name,g in families:
        ex=g.late.sum()-len(g)*overall_late
        top.append((fam,name,len(g),int(g.late.sum()),g.on_time.mean(),ex,g))
    winners=[]
    for fam in ["Day-part","Cluster","City × category"]:
        winners.append(max([t for t in top if t[0]==fam],key=lambda t:t[5]))
    winners.sort(key=lambda t:t[5],reverse=True)
    def ci(a,b):
        gap=a.mean()-b.mean()
        se=math.sqrt(a.std(ddof=1)**2/len(a)+b.std(ddof=1)**2/len(b))
        return gap,se,gap-1.96*se,gap+1.96*se
    print("\\nB4 TOP 3 + B5 CI (minutes; segment minus comparison)")
    for fam,name,n,late,comp,ex,g in winners:
        if fam=="Day-part": other=x[x.daypart!=name]
        elif fam=="Cluster": other=x[x.cluster!=name]
        else:
            cityv,catv=name.split(" / ",1); other=x[(x.city==cityv)&(x.category!=catv)]
        gap,se,lo,hi=ci(g.delivery_minutes,other.delivery_minutes)
        print(f"{fam} | {name} | orders={n} | late={late} | compliance={comp:.4%} | excess_late={ex:.3f} | gap={gap:.3f} min | 95% CI [{lo:.3f}, {hi:.3f}]")
    print("\\nB5 ICE CREAM VS GROCERY")
    ice=x[x.category=="Ice Cream & Frozen"].delivery_minutes
    gro=x[x.category=="Grocery & Staples"].delivery_minutes
    gap,se,lo,hi=ci(ice,gro)
    print(f"All hours: gap={gap:.3f} min; 95% CI [{lo:.3f}, {hi:.3f}]")
    noev=x[x.daypart!="Evening"]
    ice2=noev[noev.category=="Ice Cream & Frozen"].delivery_minutes
    gro2=noev[noev.category=="Grocery & Staples"].delivery_minutes
    gap,se,lo,hi=ci(ice2,gro2)
    print(f"Outside Evening: gap={gap:.3f} min; 95% CI [{lo:.3f}, {hi:.3f}]")
    print("\\nD2 DRAFT AUDIT FACTS")
    print("Raw rows",len(pd.read_csv("orders_raw.csv")))
    print("Mumbai delivered",len(x[x.city=="Mumbai"]))
    print("Average delivery",x.delivery_minutes.mean(),"min",x.delivery_minutes.min())
    print("Weekly compliance",weekly["mean"].to_dict())
    print("City overall",city["mean"].to_dict())
    print("\\nE3 X2 QUERY PLAN")
    print(pd.read_sql_query("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM orders_clean WHERE cluster='Whitefield'",con).to_string(index=False))
    con.execute("CREATE INDEX idx_orders_cluster ON orders_clean(cluster)")
    print("After index:")
    print(pd.read_sql_query("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM orders_clean WHERE cluster='Whitefield'",con).to_string(index=False))
    con.close()
if __name__=="__main__": main()
