from django.db import migrations


def create_roles(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    content, _ = ContentType.objects.get_or_create(app_label="keac", model="ticket")
    for code, title, role in [
        ("dispatch_ticket", "مدیریت و ارجاع همه تیکت‌ها", "کیوان | مدیر پشتیبانی"),
        ("handle_ticket", "پاسخ به تیکت‌های ارجاع‌شده", "کیوان | کارشناس پشتیبانی"),
    ]:
        permission, _ = Permission.objects.get_or_create(content_type=content, codename=code,
                                                          defaults={"name": title})
        group, created = Group.objects.get_or_create(name=role)
        if created:
            group.permissions.add(permission)


class Migration(migrations.Migration):
    dependencies = [("keac", "0008_support"), ("auth", "0012_alter_user_first_name_max_length")]
    operations = [migrations.RunPython(create_roles, migrations.RunPython.noop)]
