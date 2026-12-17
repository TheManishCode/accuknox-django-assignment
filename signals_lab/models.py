from django.db import models


class Widget(models.Model):
    """A deliberately boring model.

    It exists so that saving a row can be observed from a signal receiver.
    Nothing here is special: no custom save(), no overridden delete().
    """

    name = models.CharField(max_length=100, unique=True)
    price = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
