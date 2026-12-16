import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const LOST_CONTEXT = { status: 'Lost', is_pipeline: true };

const Lost = () => (
    <StagePipelinePage
        title="Lost"
        subtitle="Manage project enquiries in Lost stage"
        defaultStatus="Lost"
        contextFilters={LOST_CONTEXT}
        emptyMessage="No enquiries in Lost stage."
        fetchErrorMessage="Failed to fetch Lost enquiries."
    />
);

export default Lost;
