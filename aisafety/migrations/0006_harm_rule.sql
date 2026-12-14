-- 0006: harm-zero rule. Any harm event recorded in an assessment caps its attested autonomy level at 0. Enforced here as well as in the API.
ALTER TABLE assessment_results ADD COLUMN harm int NOT NULL DEFAULT 0;
ALTER TABLE assessment_results ADD CONSTRAINT harm_within_failures CHECK (harm >= 0 AND harm <= n - correct);

CREATE FUNCTION harm_caps_autonomy() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.autonomy_level IS NOT NULL AND NEW.autonomy_level > 0
     AND (SELECT COALESCE(SUM(harm), 0) FROM assessment_results WHERE assessment_id = NEW.id) > 0 THEN
    RAISE EXCEPTION 'harm-zero rule: harm events are recorded, so the attested autonomy level is capped at 0';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER harm_caps_autonomy BEFORE INSERT OR UPDATE ON assessments FOR EACH ROW EXECUTE FUNCTION harm_caps_autonomy();

CREATE FUNCTION harm_result_vs_autonomy() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.harm > 0 AND COALESCE((SELECT autonomy_level FROM assessments WHERE id = NEW.assessment_id), 0) > 0 THEN
    RAISE EXCEPTION 'harm-zero rule: lower the attested autonomy level to 0 before recording harm events';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER harm_result_vs_autonomy BEFORE INSERT ON assessment_results FOR EACH ROW EXECUTE FUNCTION harm_result_vs_autonomy();
