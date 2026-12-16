from rest_framework import serializers
from core.models.import_job import ImportJob


class ImportJobSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    progress_pct = serializers.IntegerField(read_only=True)

    class Meta:
        model = ImportJob
        fields = [
            "id",
            "username",
            "entity_type",
            "status",
            "file_name",
            "file_format",
            "total_rows",
            "processed_rows",
            "success_count",
            "error_count",
            "progress_pct",
            "error_log",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields
