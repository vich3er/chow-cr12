-- Q1. Середня тональність за категоріями аспектів по місяцях
SELECT d.year_month, c.category_name, ROUND(AVG(f.sentiment_score),3) AS avg_sentiment, SUM(f.mention_cnt) AS mentions
FROM fact_feedback_mention f JOIN dim_date d USING(date_key) JOIN dim_concept c USING(concept_key)
WHERE d.year_month IN ('2026-03','2026-09')
GROUP BY d.year_month, c.category_name ORDER BY d.year_month, avg_sentiment;

-- Q2. Частка негативних згадувань за відділеннями у 3-му кварталі (відділення -> корпус)
SELECT dp.facility_name, dp.department_name, SUM(f.mention_cnt) AS mentions,
       ROUND(100.0*SUM(f.is_negative)/SUM(f.mention_cnt),1) AS neg_share_pct
FROM fact_feedback_mention f JOIN dim_date d USING(date_key) JOIN dim_department dp USING(department_key)
WHERE d.year_num=2026 AND d.quarter_num=3
GROUP BY dp.facility_name, dp.department_name ORDER BY neg_share_pct DESC;

-- Q3. Внесок каналів збору та їх середня тональність
SELECT ch.channel_name, COUNT(DISTINCT f.feedback_id) AS feedbacks, SUM(f.mention_cnt) AS mentions,
       ROUND(AVG(f.sentiment_score),3) AS avg_sentiment
FROM fact_feedback_mention f JOIN dim_channel ch USING(channel_key)
GROUP BY ch.channel_name ORDER BY feedbacks DESC;

-- Q4. Тональність за групою ризику пацієнта НА МОМЕНТ відгуку (SCD2)
SELECT p.risk_level, SUM(f.mention_cnt) AS mentions, ROUND(AVG(f.sentiment_score),3) AS avg_sentiment,
       ROUND(100.0*SUM(f.is_negative)/SUM(f.mention_cnt),1) AS neg_share_pct
FROM fact_feedback_mention f JOIN dim_patient p USING(patient_key)
GROUP BY p.risk_level ORDER BY CASE p.risk_level WHEN 'низький' THEN 1 WHEN 'середній' THEN 2 ELSE 3 END;

-- Q5. Середній час реагування на негативні згадування за корпусами і кварталами
SELECT dp.facility_name, d.quarter_num, COUNT(*) AS neg_mentions, ROUND(AVG(f.response_hours),1) AS avg_response_h
FROM fact_feedback_mention f JOIN dim_date d USING(date_key) JOIN dim_department dp USING(department_key)
WHERE f.is_negative=1 AND f.response_hours IS NOT NULL
GROUP BY dp.facility_name, d.quarter_num ORDER BY dp.facility_name, d.quarter_num;
