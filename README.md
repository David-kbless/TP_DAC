COMMANDES DU TP - SERVICE PRODUIT ET TESTS DE CHARGE

1. ARCHITECTURE ET DOSSIERS

Racine : /home/kossiy/3A/TP_DAC
Eureka : eureka-server, port 8761
Produit : produit-service, ports 8084 puis 8085
LB Produit : produit-lb, port 8086 (load balancer dédié au service Produit)
LB Hello : hello-gateway, port 8082 (ne route plus que /hello)
Monitoring : monitoring-server, port 8081 (facultatif pour nos essais)
Facture : facture-service, ports 8087 puis 8088
LB Facture : facture-lb, port 8089
Kafka : conteneur Docker "kafka", port 9092 (voir section 13)
JMeter : /home/kossiy/outils/apache-jmeter-5.6.3/bin/jmeter
Plan : /home/kossiy/3A/TP_DAC/tests-charge/produits.jmx
Résultats : /home/kossiy/3A/TP_DAC/tests-charge/resultats

Ordre complet de lancement des serveurs : Kafka, Eureka, Produit, produit-lb, Facture 8087, Facture 8088, facture-lb.
NB: Chaque serveur garde son propre terminal.
Chemin attendu : JMeter -> produit-lb 8086 -> Produit 8084 et/ou 8085.
Une réponse de la Gateway doit porter X-Instance-Port: 8084 ou 8085.
X-Instance-Port: 8086 révèle ici qu'un Produit a été lancé à la place de la Gateway.

2. SE DEPLACER ET LANCER AVEC MAVEN

Ici pour lancer eureka server :
cd $HOME/TP_DAC/eureka-server
./mvnw spring-boot:run

cd $HOME/TP_DAC/produit-lb
./mvnw spring-boot:run

cd $HOME/TP_DAC/produit-service  -- Lancement avec precision du port
./mvnw spring-boot:run -Dspring-boot.run.arguments="--server.port=8085"

3. CONSTRUIRE ET LANCER LE JAR AVEC LIMITES

cd $HOME/TP_DAC/produit-service
./mvnw package -DskipTests
ls target/*.jar

package : compiler et empaqueter l'application dans target/.
-DskipTests : ne pas exécuter les tests pendant cette construction.
ls target/*.jar : afficher les fichiers JAR construits.
NB: Après une modification du code, reconstruire le JAR avant de le relancer.

systemd-run --user --scope \
  -p CPUQuota=100% \
  -p MemoryMax=512M \
  -p MemorySwapMax=0 \
  java -Xms128m -Xmx256m -XX:ActiveProcessorCount=1 \
  -jar target/produit-service-0.0.1-SNAPSHOT.jar \
  --server.port=<port du service de test> \
  --spring.jpa.show-sql=false

Chaque lancement crée un scope distinct avec son propre budget.
Le caractère antislash en fin de ligne continue la commande sur la ligne suivante.
Ne pas ajouter de caractères après cet antislash.

systemd-run : lancer dans une unité temporaire systemd.
--user : utiliser le gestionnaire systemd de ton utilisateur.
--scope : grouper le processus lancé et ses descendants dans un scope.
-p : définir une propriété de contrôle de ressources.
CPUQuota=100% : budget équivalent à un processeur logique, partagé par les threads.
Ce quota ne fixe pas un cœur précis et ne le réserve pas exclusivement.
MemoryMax=512M : plafond de mémoire du groupe, 512 Mio.
MemorySwapMax=0 : interdire le swap pour ce groupe.
java : lancer la JVM.
-Xms128m : taille initiale du tas Java, 128 Mio.
-Xmx256m : taille maximale du tas, 256 Mio ; la mémoire totale dépasse le tas.
-XX:ActiveProcessorCount=1 : dimensionnement interne JVM pour un processeur.
Cette option seule n'impose pas de quota CPU.
-jar : exécuter le JAR indiqué.
--server.port : port spécifique de l'instance.
--spring.jpa.show-sql=false : éviter les impressions SQL à chaque requête.

4. IDENTIFIER LES PROCESSUS ET LES PORTS

pgrep -af java
pgrep -af 'java .*produit-service.*jar'

pgrep : rechercher des processus.
-a : afficher PID et commande ; -f : chercher dans la commande complète.
Dans l'expression régulière, .* signifie une suite quelconque de caractères.

ps -ww -p PID_PRODUIT,PID_GATEWAY -o pid,args

Remplacer les noms PID_* par les nombres réellement obtenus.
ps : décrire des processus ; -ww : ne pas tronquer la commande.
-p : sélectionner les PID ; -o pid,args : afficher PID et commande complète.
Le PID de Maven n'est pas celui de la JVM applicative qu'il lance.

ss -ltnp 'sport = :8086'
sudo ss -ltnp '( sport = :8084 or sport = :8086 )'

ss : inspecter les sockets ; -l : en écoute ; -t : TCP.
-n : ports numériques ; -p : processus propriétaire.
sport : port local sélectionné. sudo : afficher les informations nécessitant
des droits supplémentaires, notamment pour les processus d'autres utilisateurs.

docker ps --filter publish=8082

Lister les conteneurs actifs publiant le port 8082.

5. VERIFIER LES LIMITES SYSTEMD

cat /proc/PID_PRODUIT/cgroup

cat : afficher le fichier. Remplacer PID_PRODUIT par le PID réel.
La fin du chemin donne le nom du scope, par exemple run-xxx.scope.

systemctl --user show NOM.scope \
  -p CPUQuotaPerSecUSec \
  -p MemoryMax \
  -p MemorySwapMax

Remplacer NOM.scope par le nom trouvé.
Valeurs attendues : CPUQuotaPerSecUSec=1s ; MemoryMax=536870912 ; MemorySwapMax=0.
systemctl show : lire les propriétés ; -p : sélectionner celles à afficher.

6. OBSERVER CPU ET MEMOIRE PENDANT LA CHARGE

nproc
free -h
top
top -p PID_PRODUIT,PID_GATEWAY,PID_JMETER

nproc : nombre de processeurs disponibles.
free -h : état mémoire/swap, unités lisibles ; regarder notamment disponible.
top : suivi interactif ; -p : limiter la liste aux PID choisis.
Touche c : afficher/masquer les commandes complètes ; q : quitter top.

taskset -c 0 java -jar target/produit-service-0.0.1-SNAPSHOT.jar

EXEMPLE EXPLICATIF SEULEMENT : taskset n'est pas utilisé dans nos essais actuels.
-c 0 : autoriser uniquement le processeur logique 0 (affinité CPU).
Ce réglage ne réserve pas ce processeur et ne remplace pas un quota de temps CPU.

7. VERIFIER HTTP ET LA REPARTITION

curl -i http://localhost:8084/produits
curl -i http://localhost:8085/produits
curl -sS --connect-timeout 5 -D - -o /dev/null http://localhost:8086/produits

curl : envoyer une requête HTTP ; GET est la méthode par défaut ici.
-i : afficher les en-têtes et le corps.
-s : supprimer la progression ; -S : conserver les messages d'erreur.
--connect-timeout 5 : délai maximum de connexion en secondes.
-D - : écrire les en-têtes sur la sortie du terminal.
-o /dev/null : jeter le corps de réponse.

for i in {1..6}; do
    curl -sS -D - -o /dev/null http://localhost:8086/produits
done

Boucle Bash : six requêtes successives. Avec deux instances, vérifier les
statuts 200 et l'alternance X-Instance-Port: 8084 / 8085.
200 : succès ; 404 : ressource/route absente ; 500 : erreur de traitement.
En cas de 500 : examiner les logs applicatifs, notamment Caused by:.

8. INSTALLATION ET OUVERTURE DE JMETER

mkdir -p ~/outils
cd ~/outils
curl -fLO https://downloads.apache.org/jmeter/binaries/apache-jmeter-5.6.3.tgz
curl -fLO https://downloads.apache.org/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512
sha512sum -c apache-jmeter-5.6.3.tgz.sha512
tar -xzf apache-jmeter-5.6.3.tgz
~/outils/apache-jmeter-5.6.3/bin/jmeter --version

mkdir -p : créer le dossier et ses parents si nécessaire.
~ : dossier personnel ; curl -f : échouer sur une erreur HTTP.
-L : suivre les redirections ; -O : conserver le nom du fichier distant.
sha512sum -c : vérifier la somme de contrôle téléchargée.
tar -xzf : extraire une archive gzip depuis le fichier indiqué.
--version : afficher la version de JMeter.

JVM_ARGS="-Xms128m -Xmx512m" ~/outils/apache-jmeter-5.6.3/bin/jmeter

Ouvrir l'interface sans plan. JVM_ARGS configure la JVM de JMeter pour cette commande.
Ctrl+O : ouvrir un plan ; Ctrl+S : enregistrer le plan.

JVM_ARGS="-Xms128m -Xmx512m" \
~/outils/apache-jmeter-5.6.3/bin/jmeter \
-t $HOME/TP_DAC/tests-charge/produits.jmx

Ouvrir l'interface avec notre plan. Pas de -n : mode graphique.
Utiliser l'interface pour préparer/vérifier, la fermer pour les mesures.

9. CONFIGURATION DU PLAN JMETER

Thread Group :
  Number of Threads : ${__P(users,1)}
  Ramp-up period : ${__P(ramp,10)}
  Loop Count : Infinite
  Specify Thread lifetime / Scheduler : activé
  Duration : ${__P(duration,120)}
  Startup delay : 0

__P lit une propriété JMeter, avec une valeur par défaut après la virgule.
HTTP Request : protocole http, serveur localhost, port 8086, GET, chemin /produits.
Response Assertion : Response Code, Equals, valeur 200.
View Results Tree : désactivé pendant les mesures.
Modèle fermé : chaque utilisateur attend la réponse puis envoie sa requête suivante.
Nombre d'utilisateurs simultanés n'est pas un débit imposé en requêtes/seconde.

10. EXECUTER UN TEST SANS INTERFACE

mkdir -p /home/kossiy/3A/TP_DAC/tests-charge/resultats

JVM_ARGS="-Xms128m -Xmx512m" \
~/outils/apache-jmeter-5.6.3/bin/jmeter \
-n \
-t /home/kossiy/3A/TP_DAC/tests-charge/produits.jmx \
-Jusers=30 \
-Jramp=10 \
-Jduration=120 \
-l /home/kossiy/3A/TP_DAC/tests-charge/resultats/limite-2instances-30users-r1.jtl \
-j /home/kossiy/3A/TP_DAC/tests-charge/resultats/limite-2instances-30users-r1.log

-n : mode sans interface graphique.
-t : chemin du plan .jmx.
-Jusers=30 : 30 utilisateurs simultanés à la fin de la montée en charge.
-Jramp=10 : démarrer progressivement ces utilisateurs sur 10 secondes.
-Jduration=120 : durée configurée du groupe, montée en charge comprise.
-l : fichier des échantillons mesurés, ici CSV avec extension .jtl.
-j : journal de JMeter, distinct des mesures.

11. GENERER UN RAPPORT HTML APRES LE TEST

JVM_ARGS="-Xms128m -Xmx512m" \
~/outils/apache-jmeter-5.6.3/bin/jmeter \
-g /home/kossiy/3A/TP_DAC/tests-charge/resultats/limite-2instances-30users-r1.jtl \
-o /home/kossiy/3A/TP_DAC/tests-charge/resultats/rapport-2instances-30users-r1

-g : analyser un fichier de résultats existant, sans générer de charge.
-o : dossier du rapport ; il doit être absent ou vide.
Ouvrir index.html dans le navigateur avec l'explorateur de fichiers.
Statistics -> 95th pct : temps sous lequel se terminent 95% des requêtes.
Générer aussi le rapport du test à une instance en adaptant les chemins.

12. 
bash run.sh plan
Préparer uniquement l'ordre randomisé et une copie paramétrée du plan JMeter.

bash run.sh campaign
Lancer au moins cinq essais par couple charge/configuration via SSH.
Les scripts redémarrent uniquement leurs unités Produit tpbench-produit-*.
Chaque essai comprend une montée, une stabilisation et une mesure distinctes.
raw.jtl garde tout ; measured.jtl contient seulement la fenêtre de mesure.

13. KAFKA (EVENEMENTS PRODUITS -> INVALIDATION DU CACHE FACTURE)

Kafka tourne dans Docker (image officielle apache/kafka, un seul broker, mode KRaft sans Zookeeper).
Le lancer avant Produit et Facture, sinon ils ne peuvent ni publier ni écouter.

Premier lancement (télécharge l'image et crée le conteneur) :
sudo docker run -d --name kafka -p 9092:9092 apache/kafka:4.0.0

Vérifier qu'il a démarré :
sudo docker logs kafka | grep -i "started"

Lancements suivants (le conteneur existe déjà) :
sudo docker start kafka

Arrêter :
sudo docker stop kafka

Voir s'il tourne :
sudo docker ps

Repartir de zéro (supprime le conteneur et tous les messages) :
sudo docker rm -f kafka
puis relancer la commande "docker run" ci-dessus.

Lister les topics (produits-evenements doit apparaître après le démarrage de Produit) :
sudo docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list

Lire les événements publiés depuis le début (Ctrl+C pour quitter) :
sudo docker exec -it kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic produits-evenements --from-beginning

