-- Run privately in Cloudflare D1; never expose these queries over the collector endpoint.
-- Tagged rows intentionally do not record site. Exclude the reserved smoke-test tag.
SELECT date(hour/1000,'unixepoch') AS day, count(*) AS visits FROM (SELECT hour FROM tagged WHERE tag <> 'zz-test' UNION ALL SELECT hour FROM untagged) GROUP BY day ORDER BY day DESC;
SELECT page, count(*) AS visits FROM (SELECT page FROM tagged WHERE tag <> 'zz-test' UNION ALL SELECT page FROM untagged) GROUP BY page ORDER BY visits DESC;
SELECT tag, page, count(*) AS visits FROM tagged WHERE tag <> 'zz-test' GROUP BY tag, page ORDER BY visits DESC;
WITH counts AS (SELECT coalesce(country,'Unknown') AS label, count(*) AS n FROM untagged GROUP BY label) SELECT CASE WHEN n<5 THEN 'Other' ELSE label END AS country, sum(n) AS visits FROM counts GROUP BY 1 ORDER BY visits DESC;
WITH counts AS (SELECT coalesce(organization,'Unknown') AS label, count(*) AS n FROM untagged GROUP BY label) SELECT CASE WHEN n<5 THEN 'Other' ELSE label END AS organization, sum(n) AS visits FROM counts GROUP BY 1 ORDER BY visits DESC;
