pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo 'GitHub source code downloaded successfully'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat 'docker build -t quickbite:latest .'
            }
        }

        stage('Deploy Application') {
            steps {
                bat 'docker rm -f quickbite 2>NUL'
                bat 'docker run -d -p 5001:5000 --name quickbite quickbite:latest'
            }
        }

        stage('Verify Application') {
            steps {
                bat 'powershell -NoProfile -Command "$response = Invoke-WebRequest -Uri http://localhost:5001 -UseBasicParsing; if ($response.StatusCode -ne 200) { exit 1 }"'
                echo 'QuickBite application is responding successfully'
            }
        }
    }
}
