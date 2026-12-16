# SQLite et systèmes de fichiers en réseau (extrait de la documentation de référence)

Le verrouillage de fichiers de SQLite repose sur celui du système de fichiers. Sur de nombreux systèmes de fichiers en réseau (NFS notamment), ce verrouillage est défaillant : plusieurs machines qui écrivent dans la même base peuvent la corrompre. Le mode WAL ne fonctionne pas sur un système de fichiers en réseau.
