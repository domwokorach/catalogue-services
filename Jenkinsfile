// Declarative pipeline for cats-demo. Needs an agent with Docker: the Python
// stages run in a python container, the image stages use the host Docker.
// No pip install: stdlib only.
pipeline {
    agent any

    parameters {
        booleanParam(name: 'BUILD_IMAGE', defaultValue: false, description: 'Build and smoke-test the Docker image (also runs on main)')
    }

    options {
        timestamps()
        timeout(time: 15, unit: 'MINUTES')
        disableConcurrentBuilds(abortPrevious: true)
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        IMAGE = "cats-demo:${env.BUILD_NUMBER}"
        SMOKE_PORT = '18000'
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Syntax check') {
            agent { docker { image 'python:3.13-slim'; reuseNode true } }
            steps { sh 'python3 -m compileall -q cats tests' }
        }

        stage('Unit and HTTP tests') {
            agent { docker { image 'python:3.13-slim'; reuseNode true } }
            steps { sh 'python3 -m unittest discover -s tests -v' }
        }

        stage('Build image') {
            when { anyOf { branch 'main'; expression { params.BUILD_IMAGE } } }
            steps { sh 'docker build -t "$IMAGE" .' }
        }

        stage('Smoke test image') {
            when { anyOf { branch 'main'; expression { params.BUILD_IMAGE } } }
            steps {
                sh '''
                    docker run -d --name "cats-smoke-${BUILD_NUMBER}" -p 127.0.0.1:${SMOKE_PORT}:8000 "$IMAGE"
                    for i in $(seq 1 15); do
                        curl -fsS "http://127.0.0.1:${SMOKE_PORT}/health" && exit 0
                        sleep 2
                    done
                    docker logs "cats-smoke-${BUILD_NUMBER}"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            sh 'docker rm -f "cats-smoke-${BUILD_NUMBER}" >/dev/null 2>&1 || true'
        }
        failure {
            // Swap for slackSend / office365ConnectorSend if your Jenkins has the plugin configured.
            echo "Build ${env.BUILD_NUMBER} failed on ${env.BRANCH_NAME ?: 'n/a'}; see ${env.BUILD_URL}console"
        }
    }
}
