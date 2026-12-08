import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const BUDGETARY_CONTEXT = { is_pipeline: true, is_budgetary: 'true' };

const BudgetaryQuote = () => (
    <StagePipelinePage
        title="Budgetary Quote"
        subtitle="Manage project enquiries in Budgetary Quote stage"
        defaultStatus="Budgetary Quote"
        contextFilters={BUDGETARY_CONTEXT}
        emptyMessage="No enquiries in Budgetary Quote stage."
        fetchErrorMessage="Failed to fetch Budgetary Quote enquiries."
        showTotalBadge={true}
    />
);

export default BudgetaryQuote;
