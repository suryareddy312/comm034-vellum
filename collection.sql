CREATE TABLE catalogue (
    series VARCHAR NOT NULL,
    item VARCHAR NOT NULL,
    label VARCHAR,
    quantity BIGINT,
    secondary BIGINT,
    observed VARCHAR
);
-- statement
SELECT count(*) AS drafts,
       coalesce(sum(quantity), 0)::BIGINT AS words,
       coalesce(sum(secondary), 0)::BIGINT AS sentences,
       round(sum(quantity)/nullif(sum(secondary),0), 2) AS mean,
       count(*) FILTER (WHERE quantity <= 35) AS fits
FROM catalogue WHERE series = 'label';
-- statement
SELECT label, sum(quantity)::BIGINT AS uses, count(*) AS drafts
FROM catalogue WHERE series = 'opening'
GROUP BY label ORDER BY uses DESC, label LIMIT 8;
-- statement
SELECT quantity AS length, sum(secondary)::BIGINT AS frequency
FROM catalogue WHERE series = 'length'
GROUP BY quantity ORDER BY length;
-- statement
SELECT observed AS published, label AS source,
       quantity AS drafts, secondary AS additions
FROM catalogue WHERE series = 'run'
ORDER BY observed DESC LIMIT 10;
