// Example only: requires an agent with Python 3 and optionally Docker.
pipeline {
    agent any
    parameters { booleanParam(name: 'BUILD_IMAGE', defaultValue: false, description: 'Build local demo Docker image on a Docker-capable agent') }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Unit and HTTP tests') { steps { sh 'python3 -m unittest discover -s tests -v' } }
        stage('Build image') {
            when { expression { params.BUILD_IMAGE } }
            steps { sh 'docker build -t cats-demo:${BUILD_NUMBER} .' }
        }
    }
    post { failure { echo 'Build failed; inspect logs and notify your team through the configured Jenkins integration.' } }
}
