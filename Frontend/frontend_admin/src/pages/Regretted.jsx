import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const REGRETTED_CONTEXT = { status: 'Regretted', is_pipeline: true };

const Regretted = () => (
    <StagePipelinePage
        title="Regretted"
        subtitle="Manage project enquiries in Regretted stage"
        defaultStatus="Regretted"
        contextFilters={REGRETTED_CONTEXT}
        emptyMessage="No enquiries in Regretted stage."
        fetchErrorMessage="Failed to fetch Regretted enquiries."
    />
);

export default Regretted;
