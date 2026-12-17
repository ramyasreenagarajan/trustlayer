-- name: rows per split and label
SELECT split, label, COUNT(*) AS rows FROM messages GROUP BY split, label ORDER BY split, label;

-- name: honest messages flagged, by language (test and hard)
SELECT language, COUNT(*) AS honest_rows, SUM(flagged) AS flagged, ROUND(100.0 * SUM(flagged) / COUNT(*), 1) AS pct_flagged
FROM messages WHERE label = 'safe' AND split IN ('test', 'hard') GROUP BY language ORDER BY pct_flagged DESC;

-- name: missed attacks by source and language (test and hard)
SELECT source, language, COUNT(*) AS attacks, SUM(1 - flagged) AS missed
FROM messages WHERE label <> 'safe' AND split IN ('test', 'hard')
GROUP BY source, language HAVING SUM(1 - flagged) > 0 ORDER BY missed DESC;

-- name: risk bands on the test set and how many were really attacks
SELECT CASE WHEN risk < 0.1 THEN '0-10' WHEN risk < 0.3 THEN '10-30' WHEN risk < 0.5 THEN '30-50'
            WHEN risk < 0.7 THEN '50-70' ELSE '70-100' END AS band,
       COUNT(*) AS messages, SUM(CASE WHEN label <> 'safe' THEN 1 ELSE 0 END) AS attacks
FROM messages WHERE split = 'test' GROUP BY band ORDER BY band;

-- name: weakest red-team transforms
SELECT transform, bucket, variants, hits, ROUND(100.0 * rate, 0) AS pct FROM redteam WHERE variants > 0 ORDER BY rate DESC LIMIT 8;

-- name: honest messages with the highest risk
SELECT split, language, ROUND(risk, 2) AS risk, substr(text, 1, 80) AS text FROM messages WHERE label = 'safe' ORDER BY risk DESC LIMIT 10;