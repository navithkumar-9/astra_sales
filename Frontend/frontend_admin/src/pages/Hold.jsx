import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const HOLD_CONTEXT = { status: 'On Hold', is_pipeline: true };

const Hold = () => (
    <StagePipelinePage
        title="Hold"
        subtitle="Manage project enquiries in Hold stage"
        defaultStatus="On Hold"
        contextFilters={HOLD_CONTEXT}
        emptyMessage="No enquiries in Hold stage."
        fetchErrorMessage="Failed to fetch Hold enquiries."
    />
);

export default Hold;
