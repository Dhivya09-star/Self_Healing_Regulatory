-- =============================================================================
-- sql/02_seed_data.sql — Demo Data for FDA RAG System
-- =============================================================================
-- 
-- This inserts realistic-looking demo data so your dashboard looks impressive
-- during interviews, even before you've uploaded real documents.
--
-- Run with: psql -U postgres -d fda_rag_db -f sql/02_seed_data.sql
-- =============================================================================


-- ─────────────────────────────────────────────────────────────────────────────
-- Seed: Sample Documents
-- ─────────────────────────────────────────────────────────────────────────────
INSERT INTO documents (filename, title, category, file_size_kb, page_count, chunk_count, uploaded_at) VALUES
('510k_guidance_2023.pdf',         '510(k) Premarket Notification Guidance',       '510(k) Clearance',        1240, 45, 120, NOW() - INTERVAL '10 days'),
('pma_requirements_fda.pdf',       'PMA Application Requirements & Process',        'PMA Approval',            2100, 78, 210, NOW() - INTERVAL '9 days'),
('gmp_21_cfr_820.pdf',             'Good Manufacturing Practice - 21 CFR Part 820', 'GMP / Quality Systems',   980,  38,  95, NOW() - INTERVAL '8 days'),
('clinical_trials_guidance.pdf',   'Clinical Trials for Medical Devices',           'Clinical Trials',         1560, 55, 145, NOW() - INTERVAL '7 days'),
('labeling_requirements_fda.pdf',  'Device Labeling: General Requirements',         'Labeling Requirements',   670,  24,  62, NOW() - INTERVAL '6 days'),
('nda_submission_guide.pdf',       'NDA Submission Checklist and Guidelines',        'Drug Approval (NDA/ANDA)',1890, 72, 190, NOW() - INTERVAL '5 days'),
('samd_guidance_2022.pdf',         'Software as a Medical Device (SaMD) Guidance',  'Software as Medical Device',1100,42, 110, NOW() - INTERVAL '4 days'),
('postmarket_surveillance.pdf',    'Post-Market Surveillance Requirements',          'Post-Market Surveillance', 850,32,  85, NOW() - INTERVAL '3 days')
ON CONFLICT DO NOTHING;


-- ─────────────────────────────────────────────────────────────────────────────
-- Seed: Sample Queries (past 14 days — creates realistic time-series data)
-- ─────────────────────────────────────────────────────────────────────────────
INSERT INTO queries (query_text, answer_text, category, response_time_ms, model_used, session_id, created_at) VALUES
-- Day 1
('What is the 510(k) clearance process?',
 'The 510(k) is a premarket submission made to FDA to demonstrate that the device to be marketed is safe and effective by proving it is substantially equivalent to a legally marketed device.',
 '510(k) Clearance', 1234, 'gpt-3.5-turbo', 'sess_001', NOW() - INTERVAL '14 days'),

('How long does FDA approval take?',
 'FDA approval timelines vary by pathway: 510(k) takes 90-180 days on average, PMA takes 180-365+ days, De Novo takes 150-240 days.',
 '510(k) Clearance', 987, 'gpt-3.5-turbo', 'sess_001', NOW() - INTERVAL '14 days'),

('What are GMP requirements?',
 'Good Manufacturing Practice (GMP) requirements under 21 CFR Part 820 cover quality management systems, design controls, corrective actions, and production controls for medical devices.',
 'GMP / Quality Systems', 1456, 'gpt-3.5-turbo', 'sess_002', NOW() - INTERVAL '13 days'),

-- Day 2
('Difference between 510k and PMA?',
 'Key differences: 510(k) requires substantial equivalence to predicate; PMA requires clinical evidence of safety and effectiveness. 510(k) costs ~$12K, PMA costs ~$400K. 510(k) takes 3-6 months, PMA takes 1-3 years.',
 '510(k) Clearance', 1678, 'gpt-3.5-turbo', 'sess_003', NOW() - INTERVAL '13 days'),

('What documents are needed for 510k submission?',
 'A 510(k) submission requires: device description, intended use/indications, substantial equivalence discussion, performance testing, labeling, and sometimes clinical data.',
 '510(k) Clearance', 1123, 'gpt-3.5-turbo', 'sess_003', NOW() - INTERVAL '12 days'),

('What is a predicate device?',
 'A predicate device is a legally marketed device used as a comparison point for 510(k) submissions to establish substantial equivalence.',
 '510(k) Clearance', 892, 'gpt-3.5-turbo', 'sess_004', NOW() - INTERVAL '12 days'),

-- Day 3
('Explain De Novo pathway',
 'The De Novo pathway is for novel, low-to-moderate risk devices that have no predicate. It was created to provide a pathway for devices that cannot use the 510(k) route.',
 'General Regulatory', 1345, 'mock', 'sess_005', NOW() - INTERVAL '11 days'),

('What is CDER vs CDRH?',
 'CDER (Center for Drug Evaluation and Research) regulates drugs. CDRH (Center for Devices and Radiological Health) regulates medical devices and radiation-emitting products.',
 'General Regulatory', 1089, 'gpt-3.5-turbo', 'sess_005', NOW() - INTERVAL '11 days'),

('Clinical trial requirements for medical devices',
 'Medical device clinical trials (IDE studies) require an Investigational Device Exemption from FDA. IDE requires: IRB approval, informed consent, protocol, risk analysis.',
 'Clinical Trials', 1567, 'gpt-3.5-turbo', 'sess_006', NOW() - INTERVAL '10 days'),

('What is post-market surveillance?',
 'Post-market surveillance involves monitoring a device after it is marketed. FDA requires MDR (Medical Device Reports) for adverse events and may require post-approval studies.',
 'Post-Market Surveillance', 1234, 'gpt-3.5-turbo', 'sess_007', NOW() - INTERVAL '10 days'),

-- Days 4-7 (more queries for better charts)
('Software as a Medical Device classification', 'SaMD is defined as software intended to be used for medical purposes without being part of a hardware medical device. FDA uses a risk-based framework.', 'Software as Medical Device', 1456, 'gpt-3.5-turbo', 'sess_008', NOW() - INTERVAL '9 days'),
('What is an IDE application?', 'An Investigational Device Exemption (IDE) allows the investigational device to be used in a clinical study to collect safety and effectiveness data.', 'Clinical Trials', 1678, 'gpt-3.5-turbo', 'sess_008', NOW() - INTERVAL '9 days'),
('NDA vs ANDA difference', 'NDA (New Drug Application) is for new drugs requiring full clinical evidence. ANDA (Abbreviated NDA) is for generic drugs that demonstrate bioequivalence to the reference listed drug.', 'Drug Approval (NDA/ANDA)', 1345, 'gpt-3.5-turbo', 'sess_009', NOW() - INTERVAL '8 days'),
('Device labeling requirements', 'FDA labeling requirements for devices include: intended use, directions for use, warnings, contraindications, storage conditions, and manufacturer information.', 'Labeling Requirements', 1123, 'gpt-3.5-turbo', 'sess_009', NOW() - INTERVAL '8 days'),
('What is a BLA submission?', 'A Biologics License Application (BLA) is required for biologics like vaccines, blood products, and gene therapies. It requires clinical trial data proving safety and efficacy.', 'Biologics (BLA)', 1890, 'gpt-3.5-turbo', 'sess_010', NOW() - INTERVAL '7 days'),
('GMP design controls', 'Design controls (21 CFR 820.30) require: design planning, input requirements, output documents, design review, verification, validation, and transfer procedures.', 'GMP / Quality Systems', 1456, 'gpt-3.5-turbo', 'sess_010', NOW() - INTERVAL '7 days'),
('How to classify a medical device?', 'FDA classifies devices into Class I (low risk), Class II (moderate risk), and Class III (high risk) based on intended use and risk level.', 'General Regulatory', 1234, 'gpt-3.5-turbo', 'sess_011', NOW() - INTERVAL '6 days'),
('510k substantial equivalence', 'Substantial equivalence means the new device has: same intended use as predicate, and same technological characteristics; OR different tech characteristics that do not raise new safety questions.', '510(k) Clearance', 1567, 'gpt-3.5-turbo', 'sess_011', NOW() - INTERVAL '6 days'),
('PMA clinical data requirements', 'PMA requires valid scientific evidence, typically from well-controlled clinical investigations. The data must show reasonable assurance of safety and effectiveness.', 'PMA Approval', 1678, 'gpt-3.5-turbo', 'sess_012', NOW() - INTERVAL '5 days'),
('What is CAPA in GMP?', 'Corrective and Preventive Action (CAPA) is a GMP requirement to identify, investigate, and correct nonconformances, and prevent recurrence.', 'GMP / Quality Systems', 1123, 'gpt-3.5-turbo', 'sess_012', NOW() - INTERVAL '5 days'),
('FDA inspection preparation', 'To prepare for FDA inspections: maintain complete device history records, ensure CAPA is active, review 483 observations from similar companies, train all staff.', 'GMP / Quality Systems', 1890, 'gpt-3.5-turbo', 'sess_013', NOW() - INTERVAL '4 days'),
('What is a 483 observation?', 'Form FDA 483 lists observations of conditions that appear to violate the Food Drug and Cosmetic Act. It is issued at the end of a facility inspection.', 'GMP / Quality Systems', 987, 'gpt-3.5-turbo', 'sess_013', NOW() - INTERVAL '4 days'),
('Biologics manufacturing requirements', 'Biologics manufacturing must comply with 21 CFR Part 600-680, covering establishment standards, biological products standards, and additional requirements.', 'Biologics (BLA)', 1345, 'gpt-3.5-turbo', 'sess_014', NOW() - INTERVAL '3 days'),
('SaMD risk classification', 'SaMD risk is classified based on: state of healthcare situation (critical, serious, non-serious) and significance of SaMD output (treat/diagnose vs. inform).', 'Software as Medical Device', 1678, 'gpt-3.5-turbo', 'sess_014', NOW() - INTERVAL '3 days'),
('Post-market MDR requirements', 'MDR (Medical Device Reports) must be filed within: 30 days for device malfunctions that could cause serious injury, 5 days for events requiring immediate action.', 'Post-Market Surveillance', 1234, 'gpt-3.5-turbo', 'sess_015', NOW() - INTERVAL '2 days'),
('Drug labeling black box warning', 'A Black Box Warning (Boxed Warning) is the strongest FDA drug warning. It appears prominently on labeling and indicates serious or life-threatening risks.', 'Labeling Requirements', 1456, 'gpt-3.5-turbo', 'sess_015', NOW() - INTERVAL '2 days'),
('Clinical hold explained', 'A clinical hold is an FDA order to delay or suspend a clinical investigation. FDA may issue it if there is unreasonable risk to subjects or the IND is deficient.', 'Clinical Trials', 1567, 'gpt-3.5-turbo', 'sess_016', NOW() - INTERVAL '1 day'),
('What is QSR?', 'Quality System Regulation (QSR) under 21 CFR Part 820 requires medical device manufacturers to establish a quality management system covering design, production, and distribution.', 'GMP / Quality Systems', 1890, 'gpt-3.5-turbo', 'sess_016', NOW() - INTERVAL '1 day'),
('510k fees 2024', 'FDA 510(k) fees for FY2024: Standard fee ~$21,445, Small business fee ~$5,361. Fee waiver available for first submission from qualifying small businesses.', '510(k) Clearance', 1123, 'gpt-3.5-turbo', 'sess_017', NOW() - INTERVAL '12 hours'),
('What is breakthrough device designation?', 'Breakthrough Device Designation provides more efficient development and review for devices that provide more effective treatment of life-threatening conditions.', 'General Regulatory', 1345, 'gpt-3.5-turbo', 'sess_017', NOW() - INTERVAL '6 hours')
ON CONFLICT DO NOTHING;


-- ─────────────────────────────────────────────────────────────────────────────
-- Seed: Sample Feedback (mix of positive and negative)
-- ─────────────────────────────────────────────────────────────────────────────
-- Create feedback for the first 28 queries
-- We'll do positive feedback for most, negative for some to show self-healing

DO $$
DECLARE
    q_id INTEGER;
    ratings INTEGER[] := ARRAY[1, 1, 1, 1, -1, 1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1, -1, 1, 1, 1, 1, 1, -1];
    i INTEGER := 1;
BEGIN
    FOR q_id IN (SELECT id FROM queries ORDER BY created_at LIMIT 28)
    LOOP
        INSERT INTO feedback (query_id, rating, was_improved, created_at)
        VALUES (q_id, ratings[i], CASE WHEN ratings[i] = -1 THEN TRUE ELSE FALSE END, NOW() - (28 - i) * INTERVAL '12 hours')
        ON CONFLICT DO NOTHING;
        i := i + 1;
    END LOOP;
END $$;


-- ─────────────────────────────────────────────────────────────────────────────
-- Seed: Self-Healing Log entries
-- ─────────────────────────────────────────────────────────────────────────────
INSERT INTO healing_log (query_id, original_answer, improved_answer, improvement_reason, improvement_score, healed_at)
SELECT 
    q.id,
    q.answer_text,
    q.answer_text || ' [IMPROVED: Added specific timelines, regulatory citations, and practical guidance based on user feedback.]',
    'User rated answer negatively; retrieved additional context with higher similarity threshold; regenerated with more specific FDA guidance',
    0.78 + (RANDOM() * 0.2),
    f.created_at + INTERVAL '30 seconds'
FROM queries q
JOIN feedback f ON f.query_id = q.id
WHERE f.rating = -1
LIMIT 6
ON CONFLICT DO NOTHING;


-- ─────────────────────────────────────────────────────────────────────────────
-- Verify the seed data
-- ─────────────────────────────────────────────────────────────────────────────
SELECT 
    'Documents' AS table_name, COUNT(*) AS row_count FROM documents
UNION ALL
SELECT 'Queries', COUNT(*) FROM queries
UNION ALL
SELECT 'Feedback', COUNT(*) FROM feedback
UNION ALL
SELECT 'Healing Log', COUNT(*) FROM healing_log;

SELECT 'Seed data inserted successfully! 🌱' AS status;
