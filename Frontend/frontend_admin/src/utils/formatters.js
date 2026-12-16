const PLACEHOLDER_PROJECT_NAMES = new Set(['.', '_', 'n/a', 'na', '-', '--']);

/**
 * Return the human-readable project name when valid, or an explicit fallback value.
 */
export const resolveDisplayProjectName = (enq, fallback = '') => {
    const raw = enq?.project_name?.trim();
    if (raw && !PLACEHOLDER_PROJECT_NAMES.has(raw.toLowerCase())) {
        return enq.project_name;
    }
    return fallback !== undefined ? fallback : (enq?.project_number || '');
};

/**
 * Check whether an enquiry has a non-placeholder project name distinct from its project number.
 */
export const hasDistinctProjectName = (enq) => {
    const raw = enq?.project_name?.trim();
    return Boolean(
        raw &&
        raw !== enq?.project_number &&
        !PLACEHOLDER_PROJECT_NAMES.has(raw.toLowerCase())
    );
};

/**
 * Format numeric amounts consistently in Indian Rupees without decimals.
 */
export const formatINR = (val) => {
    const num = Math.trunc(Number(val));
    if (!Number.isFinite(num)) return '₹0';
    return '₹' + num.toLocaleString('en-IN');
};

const toNullableNumber = (val) =>
    val !== '' && val !== null && val !== undefined && !isNaN(val) ? Number(val) : null;

/**
 * Normalize an Enquiry read payload into a clean PUT payload containing only writable fields.
 */
export const buildEnquiryUpdatePayload = (enq, overrides = {}) => ({
    project_number: enq.project_number,
    rfq_date: enq.rfq_date,
    rfq_no: enq.rfq_no,
    customer: enq.customer?.id ?? enq.customer,
    sbu: enq.sbu?.id ?? enq.sbu,
    project_name: enq.project_name || '',
    division: enq.division?.id ?? enq.division,
    rfq_due_date: enq.rfq_due_date,
    rfq_due_time: enq.rfq_due_time,
    rfq_assign_date: enq.rfq_assign_date,
    rfq_type: enq.rfq_type?.id ?? enq.rfq_type ?? null,
    fg_type: enq.fg_type?.id ?? enq.fg_type ?? null,
    sales_rep: enq.sales_rep?.id ?? enq.sales_rep,
    fg_details: (overrides.fg_details ?? enq.fg_details ?? []).map((fg) => ({
        ...(fg.id !== undefined ? { id: fg.id } : {}),
        fg_part_no: fg.fg_part_no,
        description: fg.description || '',
        qty: fg.qty,
        transcon_value: toNullableNumber(fg.transcon_value),
        l1_value: toNullableNumber(fg.l1_value),
    })),
    ...overrides,
    ...(overrides.fg_details
        ? {
              fg_details: overrides.fg_details.map((fg) => ({
                  ...(fg.id !== undefined ? { id: fg.id } : {}),
                  fg_part_no: fg.fg_part_no,
                  description: fg.description || '',
                  qty: fg.qty,
                  transcon_value: toNullableNumber(fg.transcon_value),
                  l1_value: toNullableNumber(fg.l1_value),
              })),
          }
        : {}),
});

const STATUS_STYLE_CONFIG = {
    'Pending with Engg': { bg: '#e0f2fe', color: '#0369a1', border: '#bae6fd', label: 'Pending with Engg' },
    'Pending with Costing': { bg: '#f3e8ff', color: '#6b21a8', border: '#e9d5ff', label: 'Pending with Costing' },
    'Sales to Quote': { bg: '#fff7ed', color: '#c2410c', border: '#ffedd5', label: 'Sales to Quote' },
    'Pending with Sales': { bg: '#fefce8', color: '#a16207', border: '#fef08a', label: 'Pending with Sales' },
    'Quote Submitted': { bg: '#f0f9ff', color: '#0284c7', border: '#bae6fd', label: 'Quote Submitted' },
    'Budgetary Quote': { bg: '#eef2ff', color: '#4f46e5', border: '#c7d2fe', label: 'Budgetary Quote' },
    'On Hold': { bg: '#fffbe6', color: '#d97706', border: '#fef3c7', label: 'On Hold' },
    'Open - L1': { bg: '#fff1f2', color: '#be123c', border: '#fecdd3', label: 'Open - L1' },
    'Won': { bg: '#ecfdf5', color: '#047857', border: '#a7f3d0', label: 'Won' },
    'Lost': { bg: '#f1f5f9', color: '#475569', border: '#e2e8f0', label: 'Lost' },
    'Regretted': { bg: '#fff5f5', color: '#c53030', border: '#feb2b2', label: 'Regretted' },
    'Quote Regretted': { bg: '#fff5f5', color: '#c53030', border: '#feb2b2', label: 'Quote Regretted' },
};

const DEFAULT_STATUS_STYLE = { bg: '#f8fafc', color: '#475569', border: '#e2e8f0', label: 'Unknown' };

export const getStatusBadgeStyle = (status) => STATUS_STYLE_CONFIG[status] || DEFAULT_STATUS_STYLE;
