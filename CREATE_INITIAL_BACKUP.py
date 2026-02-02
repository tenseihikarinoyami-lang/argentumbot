#!/usr/bin/env python3
from BACKUP_RESTORATION_SYSTEM import BackupRestoration

if __name__ == "__main__":
    system = BackupRestoration()
    print("\n" + "=" * 80)
    print("🔐 CREANDO BACKUP INICIAL DE SEGURIDAD")
    print("=" * 80)
    system.create_backup("BACKUP_INICIAL_ANTES_DE_MEJORAS")
    print("\n✅ Backup inicial creado. Ahora es seguro aplicar mejoras.\n")
