from django.db import models

class DocumentType(models.Model):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30, unique=True)
    description = models.TextField()
    guidelines = models.TextField(blank=True)
    processing_days = models.PositiveSmallIntegerField(default=3)
    active = models.BooleanField(default=True)
    available = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class DocumentRequirement(models.Model):
    document = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="requirements")
    name = models.CharField(max_length=150)
    instructions = models.TextField(blank=True)
    mandatory = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
