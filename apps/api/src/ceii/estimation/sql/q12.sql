SELECT r.dataset,r.engine,r.edition,r.policy,r.contract,r.status,f.*
FROM calculation_run r JOIN calculation_finding f USING (run)
WHERE r.dataset=:dataset AND r.run=:run ORDER BY f.code
