```bash
# GUIDE D'INSTALLATION - SPRING BOOT CLI + JDK 25 + MAVEN (UBUNTU / BASH)
# Projet TP DAC : org.ensimag / applirep / actuator / Java 25

# 1) Verifier l'environnement
cat /etc/os-release
echo "$SHELL"
java -version
javac -version

# 2) Installer JDK 25 (si le paquet existe sur votre version d'Ubuntu)
sudo apt update
sudo apt install openjdk-25-jdk

# 3) Selectionner Java 25 ET javac 25 (les versions 21 et 25 peuvent coexister)
sudo update-alternatives --config java
sudo update-alternatives --config javac

# 4) Configurer JAVA_HOME pour Bash (apres selection de javac 25)
export JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
export PATH="$JAVA_HOME/bin:$PATH"
java -version
javac -version
echo "$JAVA_HOME"


# 5) Spring Boot CLI 4.1.2 
# Exécutable : spring-4.1.2
export SPRING_HOME="$HOME/<executable_path>"
export PATH="$SPRING_HOME/bin:$PATH"
spring --version

# 6) Autocompletion Bash (facultative)
sudo apt install bash-completion
# Verifier d'abord la presence du script de completion :
ls "$SPRING_HOME/shell-completion/bash/spring"
# Creer un lien symbolique absolu (ne pas utiliser ./shell-completion/...)
sudo ln -s "$SPRING_HOME/shell-completion/bash/spring" /etc/bash_completion.d/spring
# Ouvrir un nouveau terminal ou recharger :
source ~/.bashrc
# Tester : saisir 'spring ' puis appuyer deux fois sur Tab.
# Pour ZSH a la place de Bash :
# sudo ln -s "$SPRING_HOME/shell-completion/zsh/_spring" /usr/local/share/zsh/site-functions/_spring

# 7) Creer le projet Maven (uniquement si le dossier n'existe pas deja)
cd "$HOME/<repertoire_du_projet>"
# spring init --build maven -g org.ensimag -a applirep -d actuator --java-version 25 new-sb-project
# Si le projet a déjà été généré, ne pas relancer spring init.

# 8) Verifier la configuration Maven et lancer le projet
cd "$HOME/<chemin_du_nouveau_projet_créé>"
./mvnw -version
# La ligne Java version doit indiquer 25.
# Le pom.xml doit contenir <java.version>25</java.version>.
./mvnw clean spring-boot:run
# Une fois demarre : application par defaut sur http://localhost:8080
# Actuator : http://localhost:8080/actuator/health (si endpoint expose)
# Arreter avec Ctrl+C.

# DEPANNAGE
# 'spring: command not found' : verifier SPRING_HOME et PATH, puis source ~/.bashrc.
# 'release version 25 not supported' : ./mvnw -version utilise un JDK <25.
# Verifier java -version, javac -version, echo "$JAVA_HOME" et ./mvnw -version.
# Si Maven utilise encore Java 21, corriger JAVA_HOME et relancer le terminal.
# Si le port 8080 est occupé : ./mvnw spring-boot:run -Dspring-boot.run.arguments=--server.port=8081
```
