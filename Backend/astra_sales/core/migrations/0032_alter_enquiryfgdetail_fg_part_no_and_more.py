from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("core", "0031_user_access_level"),
    ]

    operations = [
        migrations.AlterField(
            model_name="enquiryfgdetail",
            name="fg_part_no",
            field=models.CharField(db_index=True, max_length=100),
        ),
        migrations.AddIndex(
            model_name="enquiry",
            index=models.Index(
                fields=["status", "rfq_date"], name="enq_status_rfq_date_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="enquiry",
            index=models.Index(
                fields=["sales_rep", "-created_at"], name="enq_salesrep_created_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="enquiry",
            index=models.Index(
                fields=["status", "quote_date"], name="enq_stat_quote_date_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="enquiry",
            index=models.Index(
                fields=["customer", "-created_at"], name="enq_cust_created_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="user",
            index=models.Index(
                fields=["role", "is_active"], name="user_role_active_idx"
            ),
        ),
    ]
